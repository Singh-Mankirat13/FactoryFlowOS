import React from 'react'
import { ControlRoomLayout } from './layouts/ControlRoomLayout'
import { FoundationCheckSection } from './sections/FoundationCheckSection'

export function App() {
  return (
    <ControlRoomLayout>
      <FoundationCheckSection />
    </ControlRoomLayout>
  )
}

export default App
