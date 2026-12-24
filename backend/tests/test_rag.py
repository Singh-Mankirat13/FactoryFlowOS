import io
from pathlib import Path
import uuid
import zlib

from docx import Document as DocxDocument
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import delete

from app.core.config import settings
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.main import app
from app.models import Document, User, UserRole

client = TestClient(app)


def _build_minimal_pdf_bytes(text: str) -> bytes:
    """Create a valid minimal single-page PDF with real extractable text."""
    stream_data = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode("latin-1")
    compressed = zlib.compress(stream_data)
    objs = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n",
        b"4 0 obj << /Length " + str(len(compressed)).encode() + b" /Filter /FlateDecode >> stream\n" + compressed + b"\nendstream endobj\n",
        b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
    ]
    buf = io.BytesIO()
    buf.write(b"%PDF-1.4\n")
    offsets = []
    for obj in objs:
        offsets.append(buf.tell())
        buf.write(obj)
    xref_pos = buf.tell()
    buf.write(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode())
    for off in offsets:
        buf.write(f"{off:010d} 00000 n \n".encode())
    buf.write(f"trailer << /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode())
    return buf.getvalue()


def _build_docx_bytes(text: str) -> bytes:
    d = DocxDocument()
    d.add_paragraph(text)
    out = io.BytesIO()
    d.save(out)
    return out.getvalue()


@pytest.fixture()
def rag_test_ctx():
    sfx = uuid.uuid4().hex[:6]
    admin_email = f"rag.admin.{sfx}@factoryflow-os.com"
    mgr_email = f"rag.mgr.{sfx}@factoryflow-os.com"
    emp_email = f"rag.emp.{sfx}@factoryflow-os.com"

    with SessionLocal() as db:
        admin = User(email=admin_email, full_name="RAG Admin", hashed_password=hash_password("Pass1234"), role=UserRole.ADMINISTRATOR)
        mgr = User(email=mgr_email, full_name="RAG Mgr", hashed_password=hash_password("Pass1234"), role=UserRole.MANAGER)
        emp = User(email=emp_email, full_name="RAG Emp", hashed_password=hash_password("Pass1234"), role=UserRole.EMPLOYEE)
        db.add_all([admin, mgr, emp])
        db.commit()

    def _hdr(email: str) -> dict[str, str]:
        res = client.post("/api/v1/auth/login", json={"email": email, "password": "Pass1234"})
        return {"Authorization": f"Bearer {res.json()['access_token']}"}

    doc_ids: list[uuid.UUID] = []
    yield {
        "admin": _hdr(admin_email),
        "mgr": _hdr(mgr_email),
        "emp": _hdr(emp_email),
        "sfx": sfx,
        "doc_ids": doc_ids,
    }

    with SessionLocal() as db:
        if doc_ids:
            docs = db.query(Document).filter(Document.id.in_(doc_ids)).all()
            for d in docs:
                Path(d.storage_path).unlink(missing_ok=True)
            db.execute(delete(Document).where(Document.id.in_(doc_ids)))
        db.execute(delete(User).where(User.email.in_([admin_email, mgr_email, emp_email])))
        db.commit()


def test_rag_upload_formats_access_control_retrieval_and_llm_generation(rag_test_ctx, monkeypatch) -> None:
    admin = rag_test_ctx["admin"]
    mgr = rag_test_ctx["mgr"]
    emp = rag_test_ctx["emp"]
    sfx = rag_test_ctx["sfx"]

    # Reject unsupported file type and empty file
    bad_ext = client.post(
        "/api/v1/knowledge/documents",
        headers=mgr,
        files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
        data={"access_scope": "All Staff"},
    )
    assert bad_ext.status_code == 400

    empty_txt = client.post(
        "/api/v1/knowledge/documents",
        headers=mgr,
        files={"file": ("empty.txt", b"", "text/plain")},
        data={"access_scope": "All Staff"},
    )
    assert empty_txt.status_code == 400

    # Employee cannot upload (403); Manager cannot upload Owner / Admin doc (403)
    assert (
        client.post(
            "/api/v1/knowledge/documents",
            headers=emp,
            files={"file": ("emp.txt", b"hello", "text/plain")},
            data={"access_scope": "All Staff"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/knowledge/documents",
            headers=mgr,
            files={"file": ("secret.txt", b"salary policy", "text/plain")},
            data={"access_scope": "Owner / Admin"},
        ).status_code
        == 403
    )

    # 1. Upload TXT (All Staff)
    txt_res = client.post(
        "/api/v1/knowledge/documents",
        headers=mgr,
        files={
            "file": (
                f"brake_qa_{sfx}.txt",
                b"Section 2.1 Carbon Ceramic Caliper Torque: Tighten brake caliper carrier bolts to 115 Nm in cross sequence.",
                "text/plain",
            )
        },
        data={"access_scope": "All Staff"},
    )
    assert txt_res.status_code == 201
    assert txt_res.json()["status"] == "Indexed"
    rag_test_ctx["doc_ids"].append(uuid.UUID(txt_res.json()["id"]))

    # 2. Upload DOCX (Managers+)
    docx_bytes = _build_docx_bytes(
        f"Section 4.5 ECU Flashing {sfx}: Flash CAN-FD controller firmware v4.2 using 24V regulated bench supply."
    )
    docx_res = client.post(
        "/api/v1/knowledge/documents",
        headers=mgr,
        files={
            "file": (
                f"ecu_flash_{sfx}.docx",
                docx_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
        data={"access_scope": "Managers+"},
    )
    assert docx_res.status_code == 201
    assert docx_res.json()["file_format"] == "DOCX"
    rag_test_ctx["doc_ids"].append(uuid.UUID(docx_res.json()["id"]))

    # 3. Upload PDF (Owner / Admin restricted executive bonus/pricing doc)
    pdf_bytes = _build_minimal_pdf_bytes(f"Confidential Vendor Penalty Clause {sfx}: 12 percent rebate penalty.")
    pdf_res = client.post(
        "/api/v1/knowledge/documents",
        headers=admin,
        files={"file": (f"exec_penalty_{sfx}.pdf", pdf_bytes, "application/pdf")},
        data={"access_scope": "Owner / Admin"},
    )
    assert pdf_res.status_code == 201
    assert pdf_res.json()["file_format"] == "PDF"
    rag_test_ctx["doc_ids"].append(uuid.UUID(pdf_res.json()["id"]))

    # Employee lists documents -> must NEVER see Managers+ or Owner / Admin docs
    emp_docs = client.get("/api/v1/knowledge/documents", headers=emp).json()
    emp_filenames = {d["filename"] for d in emp_docs}
    assert f"brake_qa_{sfx}.txt" in emp_filenames
    assert f"ecu_flash_{sfx}.docx" not in emp_filenames
    assert f"exec_penalty_{sfx}.pdf" not in emp_filenames

    # Employee queries for confidential vendor penalty -> must NOT retrieve exec_penalty PDF!
    leak_probe = client.post(
        "/api/v1/knowledge/query",
        headers=emp,
        json={"question": f"Confidential Vendor Penalty Clause {sfx} rebate penalty"},
    )
    assert leak_probe.status_code == 200
    cited_files = {c["filename"] for c in leak_probe.json()["citations"]}
    assert f"exec_penalty_{sfx}.pdf" not in cited_files

    # Admin queries the same confidential PDF -> retrieves and cites it cleanly
    admin_probe = client.post(
        "/api/v1/knowledge/query",
        headers=admin,
        json={"question": f"Confidential Vendor Penalty Clause {sfx} rebate penalty"},
    )
    assert admin_probe.status_code == 200
    admin_files = {c["filename"] for c in admin_probe.json()["citations"]}
    assert f"exec_penalty_{sfx}.pdf" in admin_files

    # Employee queries brake caliper torque -> cites brake_qa TXT
    brake_probe = client.post(
        "/api/v1/knowledge/query",
        headers=emp,
        json={"question": "What torque should brake caliper carrier bolts be tightened to?"},
    )
    assert brake_probe.status_code == 200
    assert brake_probe.json()["citations"][0]["filename"] == f"brake_qa_{sfx}.txt"
    assert "115 Nm" in brake_probe.json()["answer"]

    # Irrelevant query with no match returns empty citations and honest missing-evidence reply
    empty_probe = client.post(
        "/api/v1/knowledge/query",
        headers=emp,
        json={"question": "xylophone nebula quantum banana recipe"},
    )
    assert empty_probe.status_code == 200
    assert empty_probe.json()["citations"] == []
    assert "no authorized workshop documents matched" in empty_probe.json()["answer"].lower()

    # Verify configured OpenAI LLM integration path using mocked httpx.post + graceful provider error fallback
    class _FakeResp:
        def raise_for_status(self):
            return None

        def json(self):
            return {"choices": [{"message": {"content": f"Tighten to 115 Nm per brake_qa_{sfx}.txt."}}]}

    monkeypatch.setattr(settings, "LLM_PROVIDER", "openai")
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "test-mock-key")
    monkeypatch.setattr("app.services.rag.llm.httpx.post", lambda *a, **kw: _FakeResp())

    llm_ok = client.post(
        "/api/v1/knowledge/query",
        headers=emp,
        json={"question": "Tighten brake caliper carrier bolts torque"},
    )
    assert llm_ok.status_code == 200
    assert llm_ok.json()["generation_mode"] == "openai"
    assert "115 Nm" in llm_ok.json()["answer"]

    # Simulate LLM timeout/error -> graceful provider_error fallback without crashing
    def _raise_err(*a, **kw):
        raise RuntimeError("Upstream timeout")

    monkeypatch.setattr("app.services.rag.llm.httpx.post", _raise_err)
    llm_err = client.post(
        "/api/v1/knowledge/query",
        headers=emp,
        json={"question": "Tighten brake caliper carrier bolts torque"},
    )
    assert llm_err.status_code == 200
    assert llm_err.json()["generation_mode"] == "provider_error"
    assert len(llm_err.json()["citations"]) > 0
