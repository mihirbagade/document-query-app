import { MotionConfig } from 'motion/react'
import AuthScreen from './components/AuthScreen.jsx'
import { useAuth } from './hooks/useAuth.js'
import Workspace from './Workspace.jsx'

export default function App() {
  const { user, notice, signIn, signOut } = useAuth()

  return (
    <MotionConfig reducedMotion="user" transition={{ duration: 0.25, ease: [0.2, 0.8, 0.2, 1] }}>
      {user === undefined ? null : user ? (
        <Workspace user={user} onSignOut={signOut} />
      ) : (
        <AuthScreen notice={notice} onSubmit={signIn} />
      )}
    </MotionConfig>
  )
}
