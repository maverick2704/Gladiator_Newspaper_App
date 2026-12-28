import React, {useState} from 'react'
import {createRoot} from 'react-dom/client'
import {BrowserRouter, Routes, Route, Navigate, Link} from 'react-router-dom'
import {ArrowRight, Eye, EyeOff, LogOut, LockKeyhole, UserRound, Newspaper as NewsIcon} from 'lucide-react'
import '@fontsource/unifrakturmaguntia/latin-400.css'
import '@fontsource-variable/dm-sans/index.css'
import '@fontsource-variable/source-serif-4/index.css'
import {AuthProvider, ProtectedRoute, roles, home, useAuth} from './auth'
import CxoPage from './pages/cxo/Page'
import ProductManagerPage from './pages/product_manager/Page'
import DevopsPage from './pages/devops/Page'
import ScrumMasterPage from './pages/scrum_master/Page'
import AgileTeamPage from './pages/agile_team/Page'
import City from './City'
import './style.css'

function Header() {
  const {user, logout} = useAuth()
  const [error,setError] = useState(false)
  return <header>
    {user && <div className="account">
      <span className="label"><NewsIcon size={16}/> Weekly edition</span>
      <strong>{roles[user.role]}</strong><span>{user.display_name || user.username}</span>
      <button onClick={() => logout().catch(() => setError(true))}><LogOut size={15}/>Log out</button>
      {error && <span role="alert">Logout failed. Please retry.</span>}
    </div>}
    <Link to={home(user)} className="masthead">Prodify Newspaper</Link>
    {!user && <div className="strip label"><span>Team intelligence</span><span>✦ &nbsp; Weekly edition &nbsp; ✦</span><span>Internal circulation</span></div>}
  </header>
}

function LoginPage() {
  const {user, login} = useAuth()
  const [visible, setVisible] = useState(false)
  const [pending, setPending] = useState(false)
  const [error, setError] = useState(false)
  if (user) return <Navigate replace to={home(user)}/>
  async function submit(event) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    setPending(true)
    setError(false)
    try { await login(form.get('username').trim(), form.get('password')) }
    catch { setError(true) }
    finally { setPending(false) }
  }
  return <main className="login">
    <section className="lead">
      <City/>
      <h1>Your week, in print.</h1>
      <p>Catch up on last week, see what needs attention today and look ahead to what’s next.</p>
    </section>
    <section className="signin">
      <form onSubmit={submit}>
        <div className="label red"><span className="dash"/>Reader sign-in</div>
        <h2>Welcome back</h2>
        <p>Sign in to read your team’s weekly edition.</p>
        <label htmlFor="username">Username</label>
        <div className="field"><UserRound/><input id="username" autoComplete="username" name="username" placeholder="Enter your username" required/></div>
        <label htmlFor="password">Password</label>
        <div className="field"><LockKeyhole/><input type={visible?'text':'password'} id="password" autoComplete="current-password" name="password" placeholder="Enter your password" required/>
          <button type="button" aria-label={visible?'Hide password':'Show password'} onClick={() => setVisible(!visible)}>{visible?<EyeOff/>:<Eye/>}</button>
        </div>
        {error && <p role="alert">Invalid username or password</p>}
        <button className="primary" disabled={pending}>{pending?'Signing in…':'Sign in'}<ArrowRight size={19}/></button>
      </form>
    </section>
  </main>
}

const rolePages = {cxo: CxoPage,product_manager: ProductManagerPage,devops: DevopsPage,scrum_master: ScrumMasterPage,agile_team: AgileTeamPage}

function App() {
  const {user} = useAuth()
  return <div className={'page ' + (user?'reader':'visitor')}>
    <Header/>
    <Routes>
      <Route path="/login" element={<LoginPage/>}/>
      {Object.entries(rolePages).map(([role, Page]) => <Route key={role} path={home({role})} element={
        <ProtectedRoute allowedRoles={[role]}><Page/></ProtectedRoute>
      }/>)}
      <Route path="/403" element={user ? <main className="loading"><h1>Access restricted</h1>
        <p>This edition is outside your assigned access.</p><Link to={home(user)}>Return to my newspaper</Link></main> : <Navigate to="/login" replace/>}/>
      <Route path="*" element={<Navigate replace to={home(user)}/>}/>
    </Routes>
    <footer><span>Prodify Newspaper</span><span>✦</span><span>For internal use only</span></footer>
  </div>
}

createRoot(document.getElementById('root')).render(<BrowserRouter><AuthProvider><App/></AuthProvider></BrowserRouter>)
