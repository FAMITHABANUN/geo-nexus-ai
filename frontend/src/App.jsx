
import { useState, useEffect, useCallback, useRef } from 'react'
import './App.css'
import GeoAssistant from './GeoAssistant.jsx'
import {
  Activity, ArrowRight, Bell, ChevronRight, FileBarChart,
  FileSearch, Fingerprint, UploadCloud, FileText, Download, CheckCircle2,
  AlertCircle, LoaderCircle, MapPin, Layers, CalendarDays, ScanSearch,
  Globe2, LayoutDashboard, LockKeyhole, LogOut, Mail, Menu,
  Mountain, Network, Settings, ShieldCheck, Sparkles, UserCircle, Users,
  X, Eye, EyeOff, RefreshCw, UserRound, KeyRound, Save, AtSign,
  ImagePlus, Trash2, Sun, Moon, Palette
} from 'lucide-react'

// API base URL. Set VITE_API_BASE_URL (build-time) for production; the
// local development backend is used when it is not set. Trailing slashes
// are removed so `${API_BASE_URL}/path` never produces a double slash.
const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'
).trim().replace(/\/+$/, '')

const NAV_ITEMS = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard, roles: ['administrator', 'geologist', 'researcher'] },
  { id: 'documents', label: 'Document Analysis', icon: FileSearch, roles: ['administrator', 'geologist'] },
  { id: 'knowledge', label: 'Knowledge Graph', icon: Network, roles: ['administrator', 'geologist', 'researcher'] },
  { id: 'assistant', label: 'GEO Assistant', icon: Activity, roles: ['administrator', 'geologist', 'researcher'] },
  { id: 'reports', label: 'Reports', icon: FileBarChart, roles: ['administrator', 'geologist', 'researcher'] },
  { id: 'users', label: 'User Management', icon: Users, roles: ['administrator'] },
  { id: 'settings', label: 'Settings', icon: Settings, roles: ['administrator', 'geologist', 'researcher'] },
]

function getToken() {
  return localStorage.getItem('geo_nexus_token') ||
    sessionStorage.getItem('geo_nexus_token')
}

function getProfilePhotoKey(user) {
  const identity = user?.id ?? user?.email ?? 'guest'
  return `geo_nexus_profile_photo_${String(identity).replace(/[^a-zA-Z0-9_-]/g, '_')}`
}

function ProfileAvatar({ name, image, className = '' }) {
  const initials = String(name || 'U').trim().split(/\s+/).slice(0, 2).map((part) => part.charAt(0)).join('').toUpperCase() || 'U'
  return (
    <div className={`geo-profile-avatar ${className}`} aria-label={`${name || 'User'} profile picture`}>
      {image ? <img src={image} alt={`${name || 'User'} profile`} /> : <span>{initials}</span>}
    </div>
  )
}

async function readResponse(response) {
  return response.json().catch(() => ({}))
}

function LandingPage({ onSignIn, onCreateAccount }) {
  const features = [
    {
      icon: FileSearch,
      title: 'Intelligent Document Analysis',
      detail: 'Extract structured geological insights from reports and scanned documents.',
    },
    {
      icon: Network,
      title: 'Geological Knowledge Graph',
      detail: 'Discover connections between minerals, formations and locations.',
    },
    {
      icon: Sparkles,
      title: 'Evidence-Grounded GEO AI',
      detail: 'Explore geological information through intelligent document-based answers.',
    },
    {
      icon: FileBarChart,
      title: 'Professional Smart Reports',
      detail: 'Transform validated geological findings into organized reports.',
    },
  ]

  return (
    <div className="geo-landing">
      <div className="geo-landing-image" aria-hidden="true" />
      <div className="geo-landing-shade" aria-hidden="true" />

      <header className="geo-landing-header">
        <a href="#home" className="geo-landing-brand" aria-label="GEO NEXUS AI home">
          <span className="geo-login-brand-icon"><img src="/geo-nexus-logo.png" alt="GEO NEXUS AI" style={{ width: 64, height: 64, objectFit: "contain" }} /></span>
          <span>
            <strong>GEO NEXUS <i>AI</i></strong>
            <small>INTELLIGENT GEOLOGICAL SYSTEM</small>
          </span>
        </a>

        <nav className="geo-landing-nav">
          <a href="#capabilities">Capabilities</a>
          <button type="button" onClick={onSignIn} className="geo-gold-outline">
            Sign in
          </button>
          <button type="button" onClick={onCreateAccount} className="geo-gold-button">
            Get started <ArrowRight size={16} />
          </button>
        </nav>
      </header>

      <main id="home" className="geo-landing-main">
        <section className="geo-landing-hero">
          <div className="geo-landing-eyebrow">
            <span />
            NEXT-GENERATION GEOLOGICAL INTELLIGENCE
          </div>

          <p className="geo-landing-kicker">TECHNOLOGY MEETS THE EARTH</p>

          <h1>
            Decode the Earth.
            <span>Discover the Data.</span>
          </h1>

          <p className="geo-landing-description">
            An intelligent geological document analysis platform that transforms
            complex reports into structured knowledge, connected insights and
            evidence-backed discoveries.
          </p>

          <div className="geo-landing-actions">
            <button
              type="button"
              onClick={onCreateAccount}
              className="geo-gold-button geo-hero-button"
            >
              Create your workspace <ArrowRight size={18} />
            </button>
            <button
              type="button"
              onClick={onSignIn}
              className="geo-landing-text-button"
            >
              Explore the platform <ChevronRight size={18} />
            </button>
          </div>

          <div className="geo-landing-trust">
            <span><ShieldCheck size={16} /> SECURE ACCESS</span>
            <span><ScanSearch size={16} /> SMART EXTRACTION</span>
            <span><Globe2 size={16} /> GEOLOGICAL INSIGHTS</span>
          </div>
        </section>

        <section id="capabilities" className="geo-landing-showcase">
          <div className="geo-landing-showcase-top">
            <span><Mountain size={17} /> THE GEO NEXUS ECOSYSTEM</span>
            <span className="geo-showcase-status">INTELLIGENCE SUITE</span>
          </div>

          <div className="geo-landing-feature-grid">
            {features.map(({ icon: Icon, title, detail }, index) => (
              <article className="geo-landing-feature" key={title}>
                <span className="geo-landing-feature-number">
                  0{index + 1}
                </span>
                <span className="geo-landing-feature-icon">
                  <Icon size={21} />
                </span>
                <h2>{title}</h2>
                <p>{detail}</p>
              </article>
            ))}
          </div>

          <p className="geo-landing-showcase-footer">
            ONE PLATFORM <span>&#9670;</span> ENDLESS GEOLOGICAL POSSIBILITIES
          </p>
        </section>
      </main>

      <footer className="geo-landing-footer">
        &copy; 2026 GEO NEXUS AI <span>&#9670;</span> INTELLIGENT GEOLOGICAL ANALYSIS SYSTEM
      </footer>
    </div>
  )
}
function App() {
  const [showPassword, setShowPassword] = useState(false)
  const [showConfirmPassword, setShowConfirmPassword] = useState(false)
  const [isRegisterMode, setIsRegisterMode] = useState(false)
  const [initialResetToken] = useState(() => new URLSearchParams(window.location.search).has('reset_token'))
  const [authMode, setAuthMode] = useState(() => new URLSearchParams(window.location.search).has('reset_token') ? 'reset' : 'login')
  const [forgotEmail, setForgotEmail] = useState('')
  const [resetToken, setResetToken] = useState(() => new URLSearchParams(window.location.search).get('reset_token') || '')
  const [newResetPassword, setNewResetPassword] = useState('')
  const [confirmResetPassword, setConfirmResetPassword] = useState('')
  const [showLanding, setShowLanding] = useState(() => !new URLSearchParams(window.location.search).has('reset_token'))
  const [registerFullName, setRegisterFullName] = useState('')
  const [registerPassword, setRegisterPassword] = useState('')
  const [confirmRegisterPassword, setConfirmRegisterPassword] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [rememberMe, setRememberMe] = useState(false)
  const [message, setMessage] = useState('')
  const [messageType, setMessageType] = useState('')
  const [loading, setLoading] = useState(false)
  const [user, setUser] = useState(null)
  const [profileImage, setProfileImage] = useState('')
  const [theme, setTheme] = useState(() => localStorage.getItem('geo_nexus_theme') || 'dark')
  const [authChecking, setAuthChecking] = useState(true)
  const [activePage, setActivePage] = useState('dashboard')
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [globalSearch, setGlobalSearch] = useState('')
  const googleButtonRef = useRef(null)

  useEffect(() => {
    localStorage.setItem('geo_nexus_theme', theme)
    document.documentElement.setAttribute('data-geo-theme', theme)
  }, [theme])

  useEffect(() => {
    const timer = window.setTimeout(() => {
      if (!user) {
        setProfileImage('')
        return
      }
      try {
        setProfileImage(localStorage.getItem(getProfilePhotoKey(user)) || '')
      } catch {
        setProfileImage('')
      }
    }, 0)

    return () => window.clearTimeout(timer)
  }, [user])

  const handleProfileImageChange = (imageData) => {
    if (!user) return
    try {
      localStorage.setItem(getProfilePhotoKey(user), imageData)
      setProfileImage(imageData)
    } catch {
      throw new Error('This image could not be saved in browser storage. Please choose a smaller image.')
    }
  }

  const handleProfileImageRemove = () => {
    if (!user) return
    localStorage.removeItem(getProfilePhotoKey(user))
    setProfileImage('')
  }

  useEffect(() => {
    const controller = new AbortController()

    const timer = window.setTimeout(() => {
      if (initialResetToken) {
        setAuthChecking(false)
        return
      }

      const token = getToken()

      if (!token) {
        setAuthChecking(false)
        return
      }

      const restoreSession = async () => {
        try {
          const response = await fetch(`${API_BASE_URL}/auth/me`, {
            headers: { Authorization: `Bearer ${token}` },
            signal: controller.signal,
          })

          const profileData = await readResponse(response)

          if (response.ok) {
            setUser(profileData)
            setActivePage('dashboard')
            setShowLanding(false)
          } else if (response.status === 401 || response.status === 403) {
            localStorage.removeItem('geo_nexus_token')
            sessionStorage.removeItem('geo_nexus_token')
          } else {
            setMessage(profileData.detail || 'Unable to verify your saved session. Please sign in.')
            setMessageType('error')
          }
        } catch (error) {
          if (error.name !== 'AbortError') {
            setMessage('Unable to connect to the server while restoring your session. Please sign in.')
            setMessageType('error')
          }
        } finally {
          if (!controller.signal.aborted) {
            setAuthChecking(false)
          }
        }
      }

      void restoreSession()
    }, 0)

    return () => {
      window.clearTimeout(timer)
      controller.abort()
    }
  }, [initialResetToken])
  const handleLogin = async (event) => {
    event.preventDefault()
    setMessage('')
    setMessageType('')
    setLoading(true)

    try {
      const formData = new URLSearchParams()
      formData.append('username', email.trim())
      formData.append('password', password)

      const loginResponse = await fetch(`${API_BASE_URL}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body: formData,
      })

      const loginData = await readResponse(loginResponse)

      if (!loginResponse.ok) {
        throw new Error(loginData.detail || 'Invalid email address or password.')
      }

      if (!loginData.access_token) {
        throw new Error('Authentication token was not received.')
      }

      const token = loginData.access_token

      const profileResponse = await fetch(`${API_BASE_URL}/auth/me`, {
        headers: { Authorization: `Bearer ${token}` },
      })

      const profileData = await readResponse(profileResponse)

      if (!profileResponse.ok) {
        throw new Error(profileData.detail || 'Unable to retrieve your profile.')
      }

      localStorage.removeItem('geo_nexus_token')
      sessionStorage.removeItem('geo_nexus_token')

      if (rememberMe) {
        localStorage.setItem('geo_nexus_token', token)
      } else {
        sessionStorage.setItem('geo_nexus_token', token)
      }

      setUser(profileData)
      setActivePage('dashboard')
      setPassword('')
    } catch (error) {
      setMessage(error.message || 'Unable to connect to GEO NEXUS AI. Please try again.')
      setMessageType('error')
    } finally {
      setLoading(false)
    }
  }


  const handleGoogleCredential = useCallback(async (credentialResponse) => {
    setMessage('')
    setMessageType('')
    setLoading(true)

    try {
      const credential = credentialResponse?.credential
      if (!credential) {
        throw new Error('Google did not return a valid sign-in credential.')
      }

      const loginResponse = await fetch(`${API_BASE_URL}/auth/google`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ credential }),
      })

      const loginData = await readResponse(loginResponse)

      if (!loginResponse.ok) {
        throw new Error(loginData.detail || 'Google Sign-In failed. Please try again.')
      }

      if (!loginData.access_token) {
        throw new Error('Authentication token was not received.')
      }

      const token = loginData.access_token
      const profileResponse = await fetch(`${API_BASE_URL}/auth/me`, {
        headers: { Authorization: `Bearer ${token}` },
      })

      const profileData = await readResponse(profileResponse)

      if (!profileResponse.ok) {
        throw new Error(profileData.detail || 'Unable to retrieve your profile.')
      }

      localStorage.removeItem('geo_nexus_token')
      sessionStorage.removeItem('geo_nexus_token')

      if (rememberMe) {
        localStorage.setItem('geo_nexus_token', token)
      } else {
        sessionStorage.setItem('geo_nexus_token', token)
      }

      setUser(profileData)
      setActivePage('dashboard')
      setShowLanding(false)
      setPassword('')
    } catch (error) {
      setMessage(error.message || 'Google Sign-In could not be completed.')
      setMessageType('error')
    } finally {
      setLoading(false)
    }
  }, [rememberMe])

  useEffect(() => {
    if (showLanding || authMode !== 'login' || isRegisterMode) return undefined

    const clientId = import.meta.env.VITE_GOOGLE_CLIENT_ID
    if (!clientId) {
      let cancelled = false
      const timer = window.setTimeout(() => {
        if (!cancelled) {
          setMessage('Google Sign-In is not configured in the frontend.')
          setMessageType('error')
        }
      }, 0)

      return () => {
        cancelled = true
        window.clearTimeout(timer)
      }
    }

    let cancelled = false
    let script = document.querySelector('script[data-geo-google-identity="true"]')

    const renderGoogleButton = () => {
      if (cancelled || !googleButtonRef.current || !window.google?.accounts?.id) return

      window.google.accounts.id.initialize({
        client_id: clientId,
        callback: handleGoogleCredential,
      })

      googleButtonRef.current.innerHTML = ''
      window.google.accounts.id.renderButton(googleButtonRef.current, {
        theme: 'outline',
        size: 'large',
        shape: 'pill',
        text: 'continue_with',
        logo_alignment: 'left',
        width: 320,
      })
    }

    const handleScriptError = () => {
      if (!cancelled) {
        setMessage('Unable to load Google Sign-In. Check your internet connection and try again.')
        setMessageType('error')
      }
    }

    if (window.google?.accounts?.id) {
      renderGoogleButton()
    } else {
      const isNewScript = !script

      if (!script) {
        script = document.createElement('script')
        script.src = 'https://accounts.google.com/gsi/client'
        script.async = true
        script.defer = true
        script.dataset.geoGoogleIdentity = 'true'
      }

      script.addEventListener('load', renderGoogleButton)
      script.addEventListener('error', handleScriptError)

      if (isNewScript) {
        document.head.appendChild(script)
      }
    }

    return () => {
      cancelled = true
      if (script) {
        script.removeEventListener('load', renderGoogleButton)
        script.removeEventListener('error', handleScriptError)
      }
    }
  }, [showLanding, authMode, isRegisterMode, handleGoogleCredential])

  const handleRegister = async (event) => {
    event.preventDefault()
    setMessage('')
    setMessageType('')

    if (registerPassword !== confirmRegisterPassword) {
      setMessage('Your password and confirm password do not match.')
      setMessageType('error')
      return
    }

    if (registerPassword.length < 8 || registerPassword.length > 128) {
      setMessage('Password must contain between 8 and 128 characters.')
      setMessageType('error')
      return
    }

    setLoading(true)

    try {
      const response = await fetch(`${API_BASE_URL}/auth/register`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          full_name: registerFullName.trim(),
          email: email.trim().toLowerCase(),
          password: registerPassword,
        }),
      })

      const data = await readResponse(response)

      if (!response.ok) {
        const detail = Array.isArray(data.detail)
          ? data.detail.map((item) => item.msg || 'Invalid registration details.').join(' ')
          : data.detail
        throw new Error(detail || 'Unable to create your account. Please try again.')
      }

      setIsRegisterMode(false)
      setPassword('')
      setRegisterPassword('')
      setConfirmRegisterPassword('')
      setShowPassword(false)
      setShowConfirmPassword(false)
      setMessage('Your account has been created successfully! A welcome email has been scheduled. Please sign in with your new account.')
      setMessageType('success')
    } catch (error) {
      setMessage(error.message || 'Unable to connect to GEO NEXUS AI. Please try again.')
      setMessageType('error')
    } finally {
      setLoading(false)
    }
  }

  const handleForgotPassword = async (event) => {
    event.preventDefault()
    setMessage('')
    setMessageType('')

    const normalizedEmail = forgotEmail.trim().toLowerCase()

    if (!normalizedEmail) {
      setMessage('Please enter your registered email address.')
      setMessageType('error')
      return
    }

    setLoading(true)

    try {
      const response = await fetch(`${API_BASE_URL}/auth/forgot-password`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: normalizedEmail }),
      })

      const data = await readResponse(response)

      if (!response.ok) {
        throw new Error(data.detail || 'Unable to process your request. Please try again.')
      }

      setMessage(data.message || 'If an eligible account exists, password reset instructions will be sent to its registered email address.')
      setMessageType('success')
    } catch (error) {
      setMessage(error.message || 'Unable to connect to the server. Please try again.')
      setMessageType('error')
    } finally {
      setLoading(false)
    }
  }

  const handleResetPassword = async (event) => {
    event.preventDefault()
    setMessage('')
    setMessageType('')

    if (!resetToken) {
      setMessage('The password-reset link is missing or invalid. Please request a new link.')
      setMessageType('error')
      return
    }

    if (newResetPassword !== confirmResetPassword) {
      setMessage('Your new password and confirmation do not match.')
      setMessageType('error')
      return
    }

    if (newResetPassword.length < 8 || newResetPassword.length > 128) {
      setMessage('Password must contain between 8 and 128 characters.')
      setMessageType('error')
      return
    }

    setLoading(true)

    try {
      const response = await fetch(`${API_BASE_URL}/auth/reset-password`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          token: resetToken,
          new_password: newResetPassword,
        }),
      })

      const data = await readResponse(response)

      if (!response.ok) {
        throw new Error(data.detail || 'Unable to reset your password. Please request a new link.')
      }

      localStorage.removeItem('geo_nexus_token')
      sessionStorage.removeItem('geo_nexus_token')

      setPassword('')
      setNewResetPassword('')
      setConfirmResetPassword('')
      setResetToken('')
      setAuthMode('login')
      setIsRegisterMode(false)
      window.history.replaceState({}, document.title, window.location.pathname)

      setMessage(data.message || 'Your password has been reset successfully. Please sign in with your new password.')
      setMessageType('success')
    } catch (error) {
      setMessage(error.message || 'Unable to connect to the server. Please try again.')
      setMessageType('error')
    } finally {
      setLoading(false)
    }
  }

  const handleLogout = () => {
    localStorage.removeItem('geo_nexus_token')
    sessionStorage.removeItem('geo_nexus_token')
    setUser(null)
    setEmail('')
    setPassword('')
    setActivePage('dashboard')
    setMessage('You have successfully signed out.')
    setMessageType('success')
  }

  const normalizedRole = String(user?.role || '').toLowerCase()
  const visibleNavItems = NAV_ITEMS.filter((item) => item.roles.includes(normalizedRole))
  const activeItem = NAV_ITEMS.find((item) => item.id === activePage)

  if (authChecking) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-[#090711] text-white">
        <div className="flex flex-col items-center gap-4">
          <LoaderCircle size={34} className="animate-spin text-amber-300" />
          <p className="text-sm tracking-wide text-gray-300">Restoring your GEO NEXUS AI session...</p>
        </div>
      </main>
    )
  }
  return (
    <main data-geo-theme={theme} className={`geo-app-shell relative min-h-screen overflow-hidden ${theme === 'light' ? 'geo-theme-light' : 'geo-theme-dark'}`}>
      <div className="glow-orb left-[-150px] top-[-120px] h-[400px] w-[400px] bg-violet-700/25" />
      <div className="glow-orb right-[-120px] top-[25%] h-[350px] w-[350px] bg-indigo-600/20" />
      <div className="glow-orb bottom-[-180px] left-[40%] h-[400px] w-[400px] bg-cyan-700/10" />
      <div className="geological-grid pointer-events-none absolute inset-0 opacity-50" />

      {!user ? (
        showLanding ? (
          <LandingPage
            onSignIn={() => { setAuthMode('login'); setIsRegisterMode(false); setShowLanding(false); setMessage(''); setMessageType('') }}
            onCreateAccount={() => { setAuthMode('login'); setIsRegisterMode(true); setShowLanding(false); setMessage(''); setMessageType('') }}
          />
        ) : (
        <div className={`geo-login-screen relative min-h-screen ${isRegisterMode ? 'overflow-x-hidden' : 'overflow-hidden'}`}>
          <div className="geo-login-backdrop" aria-hidden="true" />
          <div className="geo-login-vignette" aria-hidden="true" />

          <header className="geo-login-header relative z-10 flex items-center justify-between px-6 py-5 md:px-12 lg:px-16">
            <div className="flex items-center gap-3">
              <div className="geo-login-brand-icon"><img src="/geo-nexus-logo.png" alt="GEO NEXUS AI" style={{ width: 64, height: 64, objectFit: "contain" }} /></div>
              <div>
                <h1 className="text-lg font-extrabold tracking-[0.07em] text-white sm:text-xl">GEO NEXUS <span className="text-violet-300">AI</span></h1>
                <p className="mt-0.5 text-[8px] font-semibold tracking-[0.25em] text-blue-100/70 sm:text-[9px]">INTELLIGENT GEOLOGICAL ANALYSIS</p>
              </div>
            </div>
            <div className="hidden items-center gap-2 rounded-full border border-emerald-300/20 bg-emerald-300/[0.07] px-4 py-2 sm:flex">
              <span className="h-2 w-2 animate-pulse rounded-full bg-emerald-300" />
              <span className="text-[10px] font-semibold tracking-[0.12em] text-emerald-200">SECURE INTELLIGENCE PLATFORM</span>
            </div>
          </header>

          <div className="geo-login-layout relative z-10 mx-auto grid w-full max-w-[1540px] items-center gap-10 px-6 pb-12 pt-8 md:px-12 lg:min-h-[calc(100vh-150px)] lg:grid-cols-[1.08fr_.92fr] lg:gap-14 lg:px-16 lg:pb-14 lg:pt-3">
            <section className="geo-login-intro max-w-[700px]">
              <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-violet-300/25 bg-violet-300/[0.09] px-4 py-2 backdrop-blur-md">
                <Sparkles size={14} className="text-violet-200" />
                <span className="text-[10px] font-bold tracking-[0.2em] text-violet-100">INTELLIGENCE BEYOND DOCUMENTS</span>
              </div>
              <h2 className="max-w-[680px] text-[2.65rem] font-extrabold leading-[1.08] tracking-[-0.045em] text-white sm:text-5xl lg:text-[3.65rem] xl:text-[4.15rem]">
                Intelligence Beyond <span className="geo-login-gradient-text">Documents.</span>
              </h2>
              <p className="mt-6 max-w-[590px] text-sm leading-7 text-blue-50/75 sm:text-base sm:leading-8">
                Discover the hidden layers of geological data. Transform complex documents into meaningful insights, explore connections and unlock a smarter way to understand our planet.
              </p>

              <div className="mt-9 grid max-w-[620px] gap-3 sm:grid-cols-2">
                <div className="geo-login-feature"><span className="geo-login-feature-icon violet"><FileSearch size={19} /></span><div><h3>Smart Analysis</h3><p>Extract valuable geological information.</p></div></div>
                <div className="geo-login-feature"><span className="geo-login-feature-icon cyan"><Network size={19} /></span><div><h3>Knowledge Graph</h3><p>Explore connected geological entities.</p></div></div>
                <div className="geo-login-feature"><span className="geo-login-feature-icon blue"><FileBarChart size={19} /></span><div><h3>Insightful Reports</h3><p>Turn extracted data into clear reports.</p></div></div>
                <div className="geo-login-feature"><span className="geo-login-feature-icon purple"><ShieldCheck size={19} /></span><div><h3>Secure & Reliable</h3><p>Protected access to your workspace.</p></div></div>
              </div>

              <div className="mt-9 flex flex-wrap items-center gap-x-7 gap-y-3 border-t border-white/15 pt-6">
                <div className="flex items-center gap-2 text-[10px] font-semibold tracking-[0.13em] text-blue-100/65"><ShieldCheck size={15} className="text-cyan-200" /> SECURE</div>
                <div className="flex items-center gap-2 text-[10px] font-semibold tracking-[0.13em] text-blue-100/65"><Sparkles size={15} className="text-violet-200" /> INNOVATIVE</div>
                <div className="flex items-center gap-2 text-[10px] font-semibold tracking-[0.13em] text-blue-100/65"><Globe2 size={15} className="text-cyan-200" /> FUTURE-READY</div>
              </div>
              <p className="mt-5 text-xs font-medium tracking-wide text-blue-100/70">One Platform. <span className="text-violet-200">Every Geological Insight.</span></p>
            </section>

            <section className="geo-login-panel-wrap mx-auto w-full max-w-[490px]">
              <div className="geo-login-panel relative overflow-hidden rounded-[30px] border p-7 sm:p-9">
                <div className="geo-login-panel-glow" aria-hidden="true" />
                <div className="relative z-10">
                  <div className="mb-7 flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <div className="geo-login-card-mark"><Mountain size={25} strokeWidth={1.5} /></div>
                      <div><p className="text-sm font-extrabold tracking-[0.08em] text-white">GEO NEXUS <span className="text-violet-300">AI</span></p><p className="mt-0.5 text-[8px] font-semibold tracking-[0.2em] text-blue-100/55">GEOLOGICAL INTELLIGENCE</p></div>
                    </div>
                    <span className="rounded-full border border-violet-200/20 bg-violet-200/[0.07] px-3 py-1.5 text-[9px] font-bold tracking-[0.15em] text-violet-100/80">{authMode === 'forgot' ? 'FORGOT PASSWORD' : authMode === 'reset' ? 'RESET PASSWORD' : isRegisterMode ? 'CREATE ACCOUNT' : 'SECURE LOGIN'}</span>
                  </div>

                  {authMode === 'forgot' ? (
                    <>
                      <div className="mb-6">
                        <p className="mb-2 text-[10px] font-bold tracking-[0.22em] text-violet-200">ACCOUNT RECOVERY</p>
                        <h2 className="text-3xl font-extrabold tracking-[-0.035em] text-white sm:text-[2.15rem]">Forgot <span className="geo-login-gradient-text">Password?</span></h2>
                        <p className="mt-2 text-sm leading-6 text-blue-100/60">Enter your registered email address. If an eligible account exists, we'll send password-reset instructions.</p>
                      </div>

                      <form onSubmit={handleForgotPassword} className="space-y-5">
                        <div>
                          <label className="mb-2 block text-xs font-semibold text-blue-50/85">Email Address</label>
                          <div className="geo-login-input-wrap"><Mail size={17} className="shrink-0 text-violet-200" /><input type="email" required autoComplete="email" value={forgotEmail} onChange={(event) => setForgotEmail(event.target.value)} placeholder="Enter your registered email" /></div>
                        </div>

                        <button type="submit" disabled={loading} className="geo-login-submit group flex h-[54px] w-full items-center justify-center gap-3 rounded-xl font-bold text-white disabled:cursor-not-allowed disabled:opacity-60">
                          {loading ? <><LoaderCircle size={17} className="animate-spin" /> Sending request...</> : <>Request Reset Link <ArrowRight size={18} className="transition group-hover:translate-x-1" /></>}
                        </button>

                        {message && <p role="status" aria-live="polite" className={`rounded-xl border p-3 text-center text-xs leading-5 ${messageType === 'success' ? 'border-emerald-300/20 bg-emerald-400/10 text-emerald-100' : 'border-red-300/20 bg-red-400/10 text-red-100'}`}>{message}</p>}
                      </form>

                      <div className="mt-6 text-center text-xs text-blue-100/55">
                        Remember your password? <button type="button" onClick={() => { setAuthMode('login'); setMessage(''); setMessageType('') }} className="font-semibold text-violet-200 transition hover:text-white">Back to Sign In</button>
                      </div>
                    </>
                  ) : authMode === 'reset' ? (
                    <>
                      <div className="mb-6">
                        <p className="mb-2 text-[10px] font-bold tracking-[0.22em] text-violet-200">SECURE ACCOUNT RECOVERY</p>
                        <h2 className="text-3xl font-extrabold tracking-[-0.035em] text-white sm:text-[2.15rem]">Create New <span className="geo-login-gradient-text">Password.</span></h2>
                        <p className="mt-2 text-sm leading-6 text-blue-100/60">Choose a new password containing 8Ã¢â‚¬â€œ128 characters.</p>
                      </div>

                      <form onSubmit={handleResetPassword} className="space-y-5">
                        <div>
                          <label className="mb-2 block text-xs font-semibold text-blue-50/85">New Password</label>
                          <div className="geo-login-input-wrap"><LockKeyhole size={17} className="shrink-0 text-violet-200" /><input type="password" required minLength={8} maxLength={128} autoComplete="new-password" value={newResetPassword} onChange={(event) => setNewResetPassword(event.target.value)} placeholder="Enter your new password" /></div>
                        </div>

                        <div>
                          <label className="mb-2 block text-xs font-semibold text-blue-50/85">Confirm New Password</label>
                          <div className="geo-login-input-wrap"><LockKeyhole size={17} className="shrink-0 text-violet-200" /><input type="password" required minLength={8} maxLength={128} autoComplete="new-password" value={confirmResetPassword} onChange={(event) => setConfirmResetPassword(event.target.value)} placeholder="Re-enter your new password" /></div>
                        </div>

                        <button type="submit" disabled={loading || !resetToken} className="geo-login-submit group flex h-[54px] w-full items-center justify-center gap-3 rounded-xl font-bold text-white disabled:cursor-not-allowed disabled:opacity-60">
                          {loading ? <><LoaderCircle size={17} className="animate-spin" /> Updating password...</> : <>Reset Password <ArrowRight size={18} className="transition group-hover:translate-x-1" /></>}
                        </button>

                        {message && <p role="status" aria-live="polite" className={`rounded-xl border p-3 text-center text-xs leading-5 ${messageType === 'success' ? 'border-emerald-300/20 bg-emerald-400/10 text-emerald-100' : 'border-red-300/20 bg-red-400/10 text-red-100'}`}>{message}</p>}
                      </form>

                      <div className="mt-6 text-center text-xs text-blue-100/55">
                        <button type="button" onClick={() => { setAuthMode('login'); setResetToken(''); setMessage(''); setMessageType(''); window.history.replaceState({}, document.title, window.location.pathname) }} className="font-semibold text-violet-200 transition hover:text-white">Back to Sign In</button>
                      </div>
                    </>
                  ) : isRegisterMode ? (
                    <>
                      <div className="mb-6">
                        <p className="mb-2 text-[10px] font-bold tracking-[0.22em] text-violet-200">JOIN GEO NEXUS AI</p>
                        <h2 className="text-3xl font-extrabold tracking-[-0.035em] text-white sm:text-[2.15rem]">Create <span className="geo-login-gradient-text">Account.</span></h2>
                        <p className="mt-2 text-sm leading-6 text-blue-100/60">Create your secure workspace and begin exploring geological insights.</p>
                      </div>

                      <form onSubmit={handleRegister} className="space-y-4">
                        <div>
                          <label className="mb-2 block text-xs font-semibold text-blue-50/85">Full Name</label>
                          <div className="geo-login-input-wrap"><UserRound size={17} className="shrink-0 text-violet-200" /><input type="text" required minLength={2} maxLength={150} autoComplete="name" value={registerFullName} onChange={(event) => setRegisterFullName(event.target.value)} placeholder="Enter your full name" /></div>
                        </div>
                        <div>
                          <label className="mb-2 block text-xs font-semibold text-blue-50/85">Email Address</label>
                          <div className="geo-login-input-wrap"><Mail size={17} className="shrink-0 text-violet-200" /><input type="email" required autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} placeholder="Enter your email address" /></div>
                        </div>
                        <div>
                          <label className="mb-2 block text-xs font-semibold text-blue-50/85">Password</label>
                          <div className="geo-login-input-wrap"><LockKeyhole size={17} className="shrink-0 text-violet-200" /><input type={showPassword ? 'text' : 'password'} required minLength={8} maxLength={128} autoComplete="new-password" value={registerPassword} onChange={(event) => setRegisterPassword(event.target.value)} placeholder="Create a password (8Ã¢â‚¬â€œ128 characters)" /><button type="button" onClick={() => setShowPassword((value) => !value)} className="geo-login-eye" aria-label={showPassword ? 'Hide password' : 'Show password'}>{showPassword ? <EyeOff size={18} /> : <Eye size={18} />}</button></div>
                        </div>
                        <div>
                          <label className="mb-2 block text-xs font-semibold text-blue-50/85">Confirm Password</label>
                          <div className="geo-login-input-wrap"><LockKeyhole size={17} className="shrink-0 text-violet-200" /><input type={showConfirmPassword ? 'text' : 'password'} required minLength={8} maxLength={128} autoComplete="new-password" value={confirmRegisterPassword} onChange={(event) => setConfirmRegisterPassword(event.target.value)} placeholder="Re-enter your password" /><button type="button" onClick={() => setShowConfirmPassword((value) => !value)} className="geo-login-eye" aria-label={showConfirmPassword ? 'Hide confirm password' : 'Show confirm password'}>{showConfirmPassword ? <EyeOff size={18} /> : <Eye size={18} />}</button></div>
                        </div>
                        <div className="rounded-xl border border-violet-300/15 bg-violet-300/[0.06] px-3 py-2.5 text-[10px] leading-5 text-violet-100/70"><ShieldCheck size={14} className="mr-2 inline text-violet-200" />New accounts are securely assigned the Researcher role. Administrator access is managed separately.</div>
                        <button type="submit" disabled={loading} className="geo-login-submit group flex h-[54px] w-full items-center justify-center gap-3 rounded-xl font-bold text-white disabled:cursor-not-allowed disabled:opacity-60">
                          {loading ? <><LoaderCircle size={17} className="animate-spin" /> Creating account...</> : <>Create Account <ArrowRight size={18} className="transition group-hover:translate-x-1" /></>}
                        </button>
                        {message && <p role="status" aria-live="polite" className={`rounded-xl border p-3 text-center text-xs leading-5 ${messageType === 'success' ? 'border-emerald-300/20 bg-emerald-400/10 text-emerald-100' : 'border-red-300/20 bg-red-400/10 text-red-100'}`}>{message}</p>}
                      </form>

                      <div className="mt-6 text-center text-xs text-blue-100/55">Already have an account? <button type="button" onClick={() => { setAuthMode('login'); setIsRegisterMode(false); setMessage(''); setMessageType(''); setRegisterPassword(''); setConfirmRegisterPassword('') }} className="font-semibold text-violet-200 transition hover:text-white">Sign in</button></div>
                    </>
                  ) : (
                    <>
                      <div className="mb-7">
                        <p className="mb-2 text-[10px] font-bold tracking-[0.22em] text-violet-200">WELCOME TO YOUR WORKSPACE</p>
                        <h2 className="text-3xl font-extrabold tracking-[-0.035em] text-white sm:text-[2.15rem]">Welcome <span className="geo-login-gradient-text">Back!</span></h2>
                        <p className="mt-2 text-sm leading-6 text-blue-100/60">Sign in to continue your geological discovery journey.</p>
                      </div>

                      <form onSubmit={handleLogin} className="space-y-5">
                        <div>
                          <label className="mb-2 block text-xs font-semibold text-blue-50/85">Email Address</label>
                          <div className="geo-login-input-wrap"><Mail size={17} className="shrink-0 text-violet-200" /><input type="email" required autoComplete="username" value={email} onChange={(event) => setEmail(event.target.value)} placeholder="Enter your email address" /></div>
                        </div>
                        <div>
                          <div className="mb-2 flex items-center justify-between"><label className="text-xs font-semibold text-blue-50/85">Password</label><span className="text-[10px] text-violet-200/75">Protected access</span></div>
                          <div className="geo-login-input-wrap"><LockKeyhole size={17} className="shrink-0 text-violet-200" /><input type={showPassword ? 'text' : 'password'} required autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} placeholder="Enter your password" /><button type="button" onClick={() => setShowPassword(!showPassword)} className="geo-login-eye" aria-label={showPassword ? 'Hide password' : 'Show password'}>{showPassword ? <EyeOff size={18} /> : <Eye size={18} />}</button></div>
                        </div>
                        <div className="flex items-center justify-between gap-3 text-[11px]">
                          <label className="flex cursor-pointer items-center gap-2 text-blue-100/65"><input type="checkbox" checked={rememberMe} onChange={(event) => setRememberMe(event.target.checked)} className="h-4 w-4 accent-violet-500" />Remember me</label>
                          <button type="button" onClick={() => { setAuthMode('forgot'); setForgotEmail(email); setMessage(''); setMessageType('') }} className="font-semibold text-violet-200/80 transition hover:text-white">Forgot password?</button>
                        </div>
                        <button type="submit" disabled={loading} className="geo-login-submit group flex h-[54px] w-full items-center justify-center gap-3 rounded-xl font-bold text-white disabled:cursor-not-allowed disabled:opacity-60">
                          {loading ? <><LoaderCircle size={17} className="animate-spin" /> Signing in...</> : <>Sign In to GEO NEXUS <ArrowRight size={18} className="transition group-hover:translate-x-1" /></>}
                        </button>
                        {message && <p role="status" aria-live="polite" className={`rounded-xl border p-3 text-center text-xs leading-5 ${messageType === 'success' ? 'border-emerald-300/20 bg-emerald-400/10 text-emerald-100' : 'border-red-300/20 bg-red-400/10 text-red-100'}`}>{message}</p>}
                      </form>

                      <div className="mt-5">
                        <div className="mb-4 flex items-center gap-3">
                          <span className="h-px flex-1 bg-white/10" />
                          <span className="text-[9px] font-semibold tracking-[0.18em] text-blue-100/40">OR CONTINUE WITH</span>
                          <span className="h-px flex-1 bg-white/10" />
                        </div>
                        <div
                          ref={googleButtonRef}
                          className="flex min-h-[44px] justify-center"
                          aria-label="Continue with Google"
                        />
                      </div>

                      <div className="mt-6 text-center text-xs text-blue-100/55">New to GEO NEXUS AI? <button type="button" onClick={() => { setAuthMode('login'); setIsRegisterMode(true); setMessage(''); setMessageType(''); setPassword('') }} className="font-semibold text-violet-200 transition hover:text-white">Create an account</button></div>
                      <div className="my-6 flex items-center gap-3"><span className="h-px flex-1 bg-white/10" /><span className="text-[9px] font-semibold tracking-[0.2em] text-blue-100/35">GEOLOGICAL INTELLIGENCE</span><span className="h-px flex-1 bg-white/10" /></div>
                      <p className="text-center text-[11px] leading-6 text-blue-100/50">Your gateway to smarter geological exploration.<br /><span className="font-semibold text-violet-200">One Platform. Every Geological Insight.</span></p>
                    </>
                  )}
                </div>
              </div>
              <p className="mt-5 text-center text-[9px] font-medium tracking-[0.17em] text-blue-100/40">© 2026 GEO NEXUS AI · ALL RIGHTS RESERVED</p>
            </section>
          </div>

          <footer className="relative z-10 px-6 pb-5 text-center text-[9px] tracking-[0.16em] text-blue-100/30">GEO NEXUS AI <span className="mx-2 text-violet-300/60">•</span> GEOLOGICAL INTELLIGENCE PLATFORM <button type="button" onClick={() => { setShowLanding(true); setMessage(''); setMessageType('') }} className="ml-3 text-violet-200 hover:text-white">Back to home</button></footer>
        </div>
        )
      ) : (
        <div className="relative z-10 flex min-h-screen">
          {sidebarOpen && (
            <button aria-label="Close navigation overlay" onClick={() => setSidebarOpen(false)} className="fixed inset-0 z-30 bg-black/70 lg:hidden" />
          )}

          <aside className={`geo-sidebar fixed inset-y-0 left-0 z-40 flex w-[264px] flex-col border-r border-blue-300/15 bg-[#070b1c]/95 px-4 py-6 shadow-[12px_0_50px_rgba(0,0,0,0.25)] backdrop-blur-2xl transition-transform duration-300 lg:static lg:translate-x-0 ${sidebarOpen ? 'translate-x-0' : '-translate-x-full'}`}>
            <div className="flex items-center justify-between">
              <Brand />
              <button onClick={() => setSidebarOpen(false)} className="rounded-lg p-2 text-gray-400 hover:bg-white/5 lg:hidden" aria-label="Close menu"><X size={19} /></button>
            </div>

            <div className="mt-9">
              <p className="mb-3 px-3 text-[10px] font-semibold tracking-[0.2em] text-blue-200/60">WORKSPACE</p>
              <nav className="space-y-1">
                {visibleNavItems.map((item) => {
                  const Icon = item.icon
                  const selected = activePage === item.id
                  return (
                    <button key={item.id} onClick={() => { setActivePage(item.id); setSidebarOpen(false) }} className={`flex w-full items-center gap-3 rounded-xl px-3 py-3 text-left text-sm transition ${selected ? 'border border-cyan-300/50 bg-gradient-to-r from-blue-600/35 via-indigo-500/20 to-violet-500/20 text-white shadow-[0_0_24px_rgba(37,99,235,0.25),inset_0_0_18px_rgba(59,130,246,0.12)]' : 'text-gray-400 hover:bg-white/[0.04] hover:text-white'}`}>
                      <Icon size={18} className={selected ? 'text-violet-300' : 'text-gray-500'} />
                      <span className="flex-1">{item.label}</span>
                      {selected && <ChevronRight size={15} className="text-violet-300" />}
                    </button>
                  )
                })}
              </nav>
            </div>

            <div className="mt-auto">
              <div className="rounded-2xl border border-violet-400/15 bg-gradient-to-br from-violet-500/10 to-cyan-500/[0.04] p-4">
                <div className="mb-2 flex items-center gap-2 text-violet-300">
                  <Sparkles size={16} />
                  <span className="text-xs font-semibold">Intelligence Beyond Documents</span>
                </div>
                <p className="text-xs leading-5 text-gray-500">Discover insights hidden within geological information.</p>
              </div>

              <div className="mt-5 flex items-center gap-3 border-t border-white/[0.08] pt-5">
                <ProfileAvatar name={user.full_name} image={profileImage} className="geo-sidebar-profile-photo" />
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-semibold text-gray-200">{user.full_name}</p>
                  <p className="mt-0.5 text-[10px] capitalize tracking-wide text-violet-300">{user.role}</p>
                </div>
                <button onClick={handleLogout} title="Sign out" className="rounded-lg p-2 text-gray-500 transition hover:bg-red-500/10 hover:text-red-300"><LogOut size={17} /></button>
              </div>
            </div>
          </aside>

          <section className="min-w-0 flex-1">
            <header className="sticky top-0 z-20 flex min-h-[76px] items-center justify-between gap-4 border-b border-blue-300/10 bg-[#05091a]/90 px-4 py-3 backdrop-blur-2xl md:px-7">
              <div className="flex min-w-0 flex-1 items-center gap-3">
                <button onClick={() => setSidebarOpen(true)} className="rounded-xl border border-white/10 p-2 text-gray-300 hover:bg-white/5 lg:hidden" aria-label="Open navigation"><Menu size={19} /></button>
                <div className="relative hidden w-full max-w-[620px] items-center md:flex">
                  <ScanSearch size={18} className="absolute left-4 text-blue-200/70" />
                  <input value={globalSearch} onChange={(event) => setGlobalSearch(event.target.value)} onKeyDown={(event) => { if (event.key === 'Enter' && globalSearch.trim()) setActivePage('documents') }} placeholder="Search geological data, documents, or insights..." aria-label="Search geological workspace" className="h-11 w-full rounded-full border border-blue-300/20 bg-[#080e25]/90 pl-11 pr-5 text-sm text-white outline-none transition placeholder:text-blue-100/45 focus:border-cyan-300/60 focus:shadow-[0_0_22px_rgba(34,211,238,0.12)]" />
                </div>
                <div className="md:hidden"><p className="text-[9px] font-semibold tracking-[0.18em] text-cyan-200/70">GEOLOGICAL INTELLIGENCE</p><h1 className="mt-1 text-base font-semibold text-white">{activeItem?.label || 'Dashboard'}</h1></div>
              </div>
              <div className="flex shrink-0 items-center gap-3">
                <button title="Notifications" aria-label="Notifications" className="rounded-full border border-blue-300/20 bg-blue-500/[0.06] p-2.5 text-blue-100/80 transition hover:border-cyan-300/50 hover:text-white"><Bell size={18} /></button>
                <div className="flex items-center gap-2 rounded-full border border-blue-300/20 bg-[#0b1430]/90 py-1.5 pl-1.5 pr-3">
                  <ProfileAvatar name={user.full_name} image={profileImage} className="geo-header-profile-photo" />
                  <div className="hidden min-w-0 sm:block"><p className="max-w-[150px] truncate text-[11px] font-semibold text-white">{user.full_name}</p><p className="text-[9px] capitalize text-blue-100/60">{user.role}</p></div>
                </div>
              </div>
            </header>

            <div className="mx-auto max-w-[1500px] p-5 md:p-8">
              {activePage === 'dashboard' && <DashboardHome user={user} onNavigate={setActivePage} />}
              {activePage === 'documents' && <DocumentAnalysis />}
              {activePage === 'knowledge' && <KnowledgeGraph />}
              {activePage === 'reports' && <Reports />}
              {activePage === 'assistant' && <GeoAssistant apiBase={API_BASE_URL} getToken={getToken} />}
              {activePage === 'users' && <UserManagement currentUser={user} />}
              {activePage === 'settings' && <SettingsPage user={user} onUserUpdated={setUser} profileImage={profileImage} onProfileImageChange={handleProfileImageChange} onProfileImageRemove={handleProfileImageRemove} theme={theme} onThemeChange={setTheme} />}

              <footer className="mt-12 border-t border-white/[0.07] pt-5 text-center text-[10px] tracking-[0.16em] text-gray-600">
                © 2026 GEO NEXUS AI · ALL RIGHTS RESERVED
              </footer>
            </div>
          </section>
        </div>
      )}
    </main>
  )
}

function Brand() {
  return (
    <div className="flex flex-col items-center gap-2 px-1 text-center">
      <div className="flex h-[76px] w-[112px] items-center justify-center rounded-2xl border border-blue-300/15 bg-gradient-to-b from-blue-500/10 to-transparent shadow-[0_0_35px_rgba(37,99,235,0.18)]">
        <img src="/geo-nexus-logo.png" alt="GEO NEXUS AI" style={{ width: 100, height: 100, objectFit: "contain" }} />
      </div>
      <div>
        <h1 className="whitespace-nowrap text-[18px] font-extrabold tracking-[0.04em] text-white drop-shadow-[0_0_10px_rgba(59,130,246,0.55)]">GEO NEXUS <span className="text-amber-300">AI</span></h1>
        <p className="mt-0.5 whitespace-nowrap text-[8px] font-semibold tracking-[0.19em] text-blue-100/75">GEOLOGICAL INTELLIGENCE</p>
      </div>
    </div>
  )
}

function DashboardHome({ user, onNavigate }) {
  const roleName = String(user?.role || 'user').toLowerCase()
  const fullName = user?.full_name?.trim() || 'there'
  const [reports, setReports] = useState([])
  const [latestAnalysis, setLatestAnalysis] = useState(null)
  const [activeUsers, setActiveUsers] = useState(null)
  const [dashboardLoading, setDashboardLoading] = useState(() => Boolean(getToken()))
  const [dashboardError, setDashboardError] = useState(() =>
    getToken() ? '' : 'Your session could not be found. Please sign in again.'
  )
  const [refreshKey, setRefreshKey] = useState(0)

  useEffect(() => {
    let mounted = true

    const timer = window.setTimeout(() => {
      if (!mounted) return

      const token = getToken()
      if (!token) return

      setDashboardLoading(true)
      setDashboardError('')

      const headers = { Authorization: `Bearer ${token}` }
      const requests = [
        fetch(`${API_BASE_URL}/reports`, { headers }).then(async (response) => {
          const data = await readResponse(response)
          if (!response.ok) throw new Error(data.detail || 'Unable to load report history.')
          return Array.isArray(data.reports) ? data.reports : []
        }),
        fetch(`${API_BASE_URL}/analysis/latest`, { headers }).then(async (response) => {
          if (response.status === 404) return null
          const data = await readResponse(response)
          if (!response.ok) throw new Error(data.detail || 'Unable to load the latest analysis.')
          return data
        }),
      ]

      if (roleName === 'administrator') {
        requests.push(
          fetch(`${API_BASE_URL}/auth/users`, { headers }).then(async (response) => {
            const data = await readResponse(response)
            if (!response.ok) throw new Error(data.detail || 'Unable to load user information.')
            return Array.isArray(data) ? data.filter((item) => item.is_active).length : null
          })
        )
      }

      Promise.allSettled(requests).then((results) => {
        if (!mounted) return

        const errors = []

        if (results[0].status === 'fulfilled') {
          setReports(results[0].value)
        } else {
          errors.push(results[0].reason?.message || 'Unable to load report history.')
        }

        if (results[1].status === 'fulfilled') {
          setLatestAnalysis(results[1].value)
        } else {
          errors.push(results[1].reason?.message || 'Unable to load the latest analysis.')
        }

        if (roleName === 'administrator') {
          if (results[2]?.status === 'fulfilled') {
            setActiveUsers(results[2].value)
          } else {
            errors.push(results[2]?.reason?.message || 'Unable to load active-user information.')
          }
        }

        setDashboardError(errors.join(' '))
      }).finally(() => {
        if (mounted) setDashboardLoading(false)
      })
    }, 0)

    return () => {
      mounted = false
      window.clearTimeout(timer)
    }
  }, [roleName, refreshKey])

  const countNonEmptyFields = (information) =>
    Object.values(information || {}).filter((value) =>
      value !== null && value !== undefined && value !== ''
    ).length

  const extractedFieldCount = reports.reduce(
    (total, report) => total + countNonEmptyFields(report.geological_information),
    0
  )
  const reportCount = reports.filter((report) => Boolean(report.report_id)).length
  const latestFields = countNonEmptyFields(latestAnalysis?.geological_information)

  const stats = [
    { label: 'Documents Analyzed', value: reports.length, icon: FileText, accent: 'violet', note: 'Saved geological analyses' },
    { label: 'Extracted Data Fields', value: extractedFieldCount, icon: Network, accent: 'green', note: 'Non-empty fields across your analyses' },
    { label: 'Reports Available', value: reportCount, icon: FileBarChart, accent: 'amber', note: 'Generated PDF reports' },
    ...(roleName === 'administrator'
      ? [{ label: 'Active Users', value: activeUsers, icon: Users, accent: 'blue', note: 'Active accounts' }]
      : [{ label: 'Latest Analysis', value: latestAnalysis ? 1 : 0, icon: ScanSearch, accent: 'blue', note: latestAnalysis ? 'Most recent analysis is available' : 'No saved analysis yet' }]),
  ]

  const modules = [
    ...(roleName !== 'researcher' ? [{ id: 'documents', icon: FileSearch, title: 'Document Analysis', description: 'Upload and extract geological insights.', accent: 'blue' }] : []),
    { id: 'knowledge', icon: Network, title: 'Knowledge Graph', description: 'Discover connections across geological data.', accent: 'green' },
    { id: 'reports', icon: FileBarChart, title: 'Reports', description: 'Generate and review geological reports.', accent: 'purple' },
    ...(roleName === 'administrator' ? [{ id: 'users', icon: Users, title: 'User Management', description: 'Manage users and their access roles.', accent: 'amber' }] : []),
    { id: 'settings', icon: Settings, title: 'Settings', description: 'Configure your workspace preferences.', accent: 'cyan' },
  ]

  const formatActivityDate = (value) => {
    if (!value) return 'Date unavailable'
    const date = new Date(value)
    if (Number.isNaN(date.getTime())) return 'Date unavailable'
    return date.toLocaleString(undefined, {
      day: 'numeric', month: 'short', year: 'numeric',
      hour: '2-digit', minute: '2-digit'
    })
  }

  return (
    <div className="geo-dashboard space-y-6">
      <section className="geo-hero relative isolate flex min-h-[245px] items-center overflow-hidden rounded-[24px] border border-blue-300/35 px-6 py-8 shadow-[0_18px_65px_rgba(0,45,130,0.24)] md:min-h-[265px] md:px-9">
        <div className="geo-hero-image" aria-hidden="true" />
        <div className="geo-hero-shade" aria-hidden="true" />
        <div className="relative z-10 max-w-[650px]">
          <p className="mb-4 inline-flex items-center gap-2 rounded-full border border-cyan-200/30 bg-blue-950/45 px-3 py-1.5 text-[10px] font-semibold tracking-[0.18em] text-cyan-100"><Sparkles size={13} /> GEOLOGICAL INTELLIGENCE WORKSPACE</p>
          <h2 className="text-3xl font-semibold leading-tight tracking-tight text-white drop-shadow-[0_2px_12px_rgba(0,0,0,0.7)] md:text-[39px]">Welcome back,<br /><span className="font-extrabold">{fullName}</span></h2>
          <p className="mt-3 max-w-[540px] text-sm leading-6 text-blue-50/90 drop-shadow-[0_2px_8px_rgba(0,0,0,0.8)]">Your geological intelligence workspace is ready. Explore insights, discover connections and unlock the power of GEO NEXUS AI.</p>
          {roleName !== 'researcher' && (<button onClick={() => onNavigate('documents')} className="geo-dashboard-document-button mt-5 inline-flex items-center gap-3 rounded-full border border-[#D6AD55]/70 bg-gradient-to-r from-[#080808] to-[#1A160D] px-6 py-2.5 text-xs font-semibold text-[#D6AD55] shadow-[0_0_20px_rgba(214,173,85,0.16)] transition hover:-translate-y-0.5 hover:border-[#F3D58A] hover:shadow-[0_0_28px_rgba(214,173,85,0.30)]"><span className="text-[#D6AD55]">Go to Document Analysis</span> <ArrowRight size={16} /></button>)}
        </div>
        <div className="absolute bottom-5 right-6 z-10 hidden rounded-lg border border-cyan-200/35 bg-slate-950/35 px-4 py-2 text-[10px] font-medium tracking-wide text-cyan-100 backdrop-blur-sm xl:block">EXPLORE <span className="mx-1 text-amber-300">•</span> ANALYSE <span className="mx-1 text-amber-300">•</span> DISCOVER</div>
      </section>

      {dashboardError && <div role="status" className="flex items-start gap-3 rounded-xl border border-amber-300/20 bg-amber-300/[0.06] px-4 py-3 text-xs leading-5 text-amber-100"><AlertCircle size={16} className="mt-0.5 shrink-0" /><span>{dashboardError} Some dashboard figures may be unavailable.</span></div>}

      <section className="grid gap-3 sm:grid-cols-2 2xl:grid-cols-4">
        {stats.map((item) => {
          const Icon = item.icon
          return <div key={item.label} className={`geo-stat geo-stat-${item.accent} flex min-h-[94px] items-center gap-4 rounded-2xl border bg-slate-950/65 px-4 py-4 backdrop-blur-xl`}>
            <div className="geo-stat-icon flex h-12 w-12 shrink-0 items-center justify-center rounded-xl"><Icon size={25} /></div>
            <div className="min-w-0"><p className="text-xs text-blue-100/75">{item.label}</p><p className="mt-1 text-[26px] font-bold leading-none text-white tabular-nums">{dashboardLoading ? 'Ã¢â‚¬â€' : item.value === null ? 'Ã¢â‚¬â€' : item.value.toLocaleString()}</p><p className="mt-1 text-[10px] text-blue-100/45">{item.note}</p></div>
          </div>
        })}
      </section>

      <section>
        <div className="mb-4 flex flex-wrap items-end justify-between gap-3"><div><h3 className="text-xl font-bold text-white">Workspace Modules</h3><p className="mt-1 text-xs text-blue-100/55">Your intelligent geological toolkit</p></div><span className="text-[11px] text-blue-100/50">Role-based access enabled</span></div>
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-5">
          {modules.map((module) => {
            const Icon = module.icon
            return <button key={module.id} onClick={() => onNavigate(module.id)} className={`geo-module geo-module-${module.accent} flex min-h-[145px] flex-col items-start rounded-2xl border p-4 text-left transition duration-300 hover:-translate-y-1 hover:brightness-110`}>
              <div className="flex w-full items-center gap-3"><div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-white/10"><Icon size={24} /></div><h4 className="text-sm font-semibold text-white">{module.title}</h4></div>
              <p className="mt-3 text-xs leading-5 text-white/70">{module.description}</p>
              <span className="mt-auto flex items-center gap-2 pt-3 text-xs font-semibold text-white">Explore <ArrowRight size={14} /></span>
            </button>
          })}
        </div>
      </section>

      <section className="grid gap-4 xl:grid-cols-[1.05fr_1.1fr_1.2fr]">
        <div className="geo-bottom-card relative flex min-h-[142px] flex-col justify-between overflow-hidden rounded-2xl border border-blue-300/20 bg-gradient-to-br from-blue-950/90 to-slate-950 p-5"><div className="relative z-10"><div className="flex items-center gap-2"><h3 className="text-sm font-semibold text-white">Project Workspace</h3><span className="rounded-full bg-cyan-300/10 px-2 py-1 text-[9px] font-bold tracking-wide text-cyan-200">WORKSPACE</span></div><p className="mt-2 max-w-[240px] text-xs leading-5 text-blue-100/60">Access your geological tools and continue exploring your project data.</p></div>{roleName !== 'researcher' && (<button onClick={() => onNavigate('documents')} className="relative z-10 mt-4 inline-flex w-fit items-center gap-2 rounded-full border border-cyan-300/50 px-4 py-2 text-[11px] font-semibold text-cyan-100 transition hover:bg-cyan-300/10">View Project <ArrowRight size={13} /></button>)}</div>
        <div className="geo-bottom-card min-h-[142px] rounded-2xl border border-indigo-300/25 bg-gradient-to-br from-[#111b3c] to-[#090e22] p-5"><div className="flex items-center gap-2"><Sparkles size={19} className="text-amber-300" /><h3 className="text-sm font-semibold text-white">Quick Insights</h3></div><p className="mt-3 text-xs leading-5 text-blue-100/65">{latestAnalysis ? `Latest document: ${latestAnalysis.filename || 'Geological PDF'}` : 'No saved geological analysis is available yet.'}</p><p className="mt-1 text-xs text-blue-100/50">{latestFields ? `${latestFields} non-empty geological fields in the latest analysis.` : 'Upload and analyse a PDF to discover extracted fields.'}</p><button onClick={() => onNavigate('knowledge')} className="mt-3 inline-flex items-center gap-2 text-[11px] font-semibold text-cyan-200 hover:text-white">View Details <ArrowRight size={13} /></button></div>
        {roleName !== 'researcher' && (<div className="geo-bottom-card min-h-[142px] rounded-2xl border border-violet-300/25 bg-gradient-to-br from-[#19143c] to-[#0a0c22] p-5"><div className="flex items-center gap-2"><Activity size={19} className="text-violet-300" /><h3 className="text-sm font-semibold text-white">Getting Started</h3></div><ol className="mt-3 space-y-2 text-xs text-blue-100/75"><li className="flex items-center gap-3"><span className="flex h-5 w-5 items-center justify-center rounded-full border border-violet-300/60 text-[10px]">1</span>Open Document Analysis</li><li className="flex items-center gap-3"><span className="flex h-5 w-5 items-center justify-center rounded-full border border-violet-300/60 text-[10px]">2</span>Upload a geological PDF</li><li className="flex items-center gap-3"><span className="flex h-5 w-5 items-center justify-center rounded-full border border-violet-300/60 text-[10px]">3</span>Review extracted insights</li></ol></div>)}
      </section>

      <section className="glass-panel rounded-2xl border border-violet-300/15 p-5 md:p-6">
        <div className="mb-5 flex flex-wrap items-center justify-between gap-3"><div><h3 className="text-lg font-bold text-white">Recent Activity</h3><p className="mt-1 text-xs text-blue-100/50">Your latest geological document analyses</p></div><div className="flex items-center gap-4"><button type="button" onClick={() => { setDashboardLoading(true); setRefreshKey((value) => value + 1) }} disabled={dashboardLoading} className="inline-flex items-center gap-2 text-xs font-semibold text-blue-100/70 transition hover:text-white disabled:cursor-wait disabled:opacity-50"><RefreshCw size={13} className={dashboardLoading ? 'animate-spin' : ''} /> Refresh</button><button type="button" onClick={() => onNavigate('reports')} className="inline-flex items-center gap-2 text-xs font-semibold text-cyan-200 transition hover:text-white">View all reports <ArrowRight size={14} /></button></div></div>
        {dashboardLoading ? (
          <div className="flex items-center gap-3 py-6 text-xs text-blue-100/50"><LoaderCircle size={17} className="animate-spin text-violet-300" /> Loading recent activity...</div>
        ) : reports.length === 0 ? (
          <div className="rounded-xl border border-white/[0.06] bg-white/[0.02] px-4 py-7 text-center"><FileSearch size={25} className="mx-auto text-gray-500" /><p className="mt-3 text-sm font-medium text-gray-300">No activity yet</p><p className="mt-1 text-xs text-gray-500">Your analyzed documents will appear here.</p>{roleName !== 'researcher' && (<button onClick={() => onNavigate('documents')} className="mt-4 text-xs font-semibold text-violet-200 hover:text-white">Analyze your first document <ArrowRight size={13} className="ml-1 inline" /></button>)}</div>
        ) : (
          <div className="space-y-2">
            {reports.slice(0, 5).map((report) => (
              <div key={report.id || report.report_id} className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-white/[0.06] bg-white/[0.025] px-4 py-3">
                <div className="flex min-w-0 items-center gap-3"><div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-violet-500/10 text-violet-300"><FileText size={18} /></div><div className="min-w-0"><p className="truncate text-sm font-medium text-gray-200">{report.filename || 'Geological document'}</p><p className="mt-1 text-[10px] text-gray-500">{formatActivityDate(report.created_at)}</p></div></div>
                <div className="flex items-center gap-3"><span className="rounded-full border border-emerald-300/15 bg-emerald-300/[0.06] px-2.5 py-1 text-[10px] text-emerald-200">{report.validation_status || 'Analyzed'}</span><button onClick={() => onNavigate('reports')} className="text-xs font-semibold text-cyan-200 hover:text-white">View</button></div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}

/* ---------------- SETTINGS MODULE ---------------- */

function SettingsPage({ user, onUserUpdated, profileImage, onProfileImageChange, onProfileImageRemove, theme, onThemeChange }) {
  const [fullName, setFullName] = useState(user?.full_name || '')
  const [savingProfile, setSavingProfile] = useState(false)
  const [profileMessage, setProfileMessage] = useState('')
  const [profileError, setProfileError] = useState('')
  const [photoError, setPhotoError] = useState('')
  const [photoMessage, setPhotoMessage] = useState('')

  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [showCurrentPassword, setShowCurrentPassword] = useState(false)
  const [showNewPassword, setShowNewPassword] = useState(false)
  const [changingPassword, setChangingPassword] = useState(false)
  const [passwordMessage, setPasswordMessage] = useState('')
  const [passwordError, setPasswordError] = useState('')

  const handlePhotoUpload = (event) => {
    const file = event.target.files?.[0]
    event.target.value = ''
    setPhotoError('')
    setPhotoMessage('')
    if (!file) return
    if (!['image/png', 'image/jpeg', 'image/webp', 'image/gif'].includes(file.type)) {
      setPhotoError('Please choose a PNG, JPG, WEBP or GIF image.')
      return
    }
    if (file.size > 2 * 1024 * 1024) {
      setPhotoError('Please choose an image smaller than 2 MB.')
      return
    }
    const reader = new FileReader()
    reader.onload = () => {
      try {
        onProfileImageChange(String(reader.result || ''))
        setPhotoMessage('Your profile picture has been updated across the workspace.')
      } catch (error) {
        setPhotoError(error.message || 'Unable to save this profile picture.')
      }
    }
    reader.onerror = () => setPhotoError('Unable to read this image. Please try another file.')
    reader.readAsDataURL(file)
  }

  const handlePhotoRemove = () => {
    onProfileImageRemove()
    setPhotoError('')
    setPhotoMessage('Your profile picture has been removed.')
  }

  const handleProfileSave = async (event) => {
    event.preventDefault()
    setProfileMessage('')
    setProfileError('')

    const trimmedName = fullName.trim()

    if (trimmedName.length < 2) {
      setProfileError('Full name must contain at least 2 characters.')
      return
    }

    const token = getToken()
    if (!token) {
      setProfileError('Your session has expired. Please sign in again.')
      return
    }

    setSavingProfile(true)

    try {
      const response = await fetch(`${API_BASE_URL}/auth/me`, {
        method: 'PATCH',
        headers: {
          Authorization: `Bearer ${token}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ full_name: trimmedName }),
      })

      const data = await readResponse(response)

      if (!response.ok) {
        throw new Error(data.detail || 'Unable to update your profile.')
      }

      onUserUpdated(data)
      setFullName(data.full_name || trimmedName)
      setProfileMessage('Your profile has been updated successfully.')
    } catch (error) {
      setProfileError(error.message || 'Unable to update your profile.')
    } finally {
      setSavingProfile(false)
    }
  }

  const handlePasswordChange = async (event) => {
    event.preventDefault()
    setPasswordMessage('')
    setPasswordError('')

    if (newPassword.length < 8) {
      setPasswordError('Your new password must contain at least 8 characters.')
      return
    }

    if (newPassword !== confirmPassword) {
      setPasswordError('New password and confirmation do not match.')
      return
    }

    if (currentPassword === newPassword) {
      setPasswordError('Your new password must be different from your current password.')
      return
    }

    const token = getToken()
    if (!token) {
      setPasswordError('Your session has expired. Please sign in again.')
      return
    }

    setChangingPassword(true)

    try {
      const response = await fetch(`${API_BASE_URL}/auth/change-password`, {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${token}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          current_password: currentPassword,
          new_password: newPassword,
        }),
      })

      const data = await readResponse(response)

      if (!response.ok) {
        throw new Error(data.detail || 'Unable to change your password.')
      }

      // The server revokes older tokens on password change and returns a
      // fresh one; keep it in the same storage the session already uses.
      if (data.access_token) {
        if (localStorage.getItem('geo_nexus_token')) {
          localStorage.setItem('geo_nexus_token', data.access_token)
        } else {
          sessionStorage.setItem('geo_nexus_token', data.access_token)
        }
      }

      setCurrentPassword('')
      setNewPassword('')
      setConfirmPassword('')
      setPasswordMessage(data.message || 'Your password has been changed successfully.')
    } catch (error) {
      setPasswordError(error.message || 'Unable to change your password.')
    } finally {
      setChangingPassword(false)
    }
  }

  const accountStatus = user?.is_active ? 'Active' : 'Inactive'
  const verificationStatus = user?.is_verified ? 'Verified' : 'Not verified'

  return (
    <div className="geo-page geo-settings-page mx-auto max-w-6xl space-y-7">
      <div className="geo-settings-hero geo-illustrated-hero geo-settings-art relative overflow-hidden rounded-3xl border p-6 md:p-8">
        <div className="geo-settings-hero-glow absolute -right-12 -top-24 h-64 w-64 rounded-full blur-[80px]" />
        <div className="relative">
          <div className="geo-settings-kicker mb-4 inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-[10px] font-semibold tracking-widest">
            <Settings size={14} /> PERSONALIZATION CENTER
          </div>
          <h2 className="text-2xl font-bold md:text-3xl">Settings & Security</h2>
          <p className="mt-3 max-w-2xl text-sm leading-7 text-gray-400">
            Personalize your identity, choose your workspace appearance and manage account security.
          </p>
        </div>
      </div>

      <section className="geo-settings-panel rounded-2xl p-5 md:p-6">
        <div className="mb-6 flex items-center gap-3">
          <div className="geo-settings-icon"><ImagePlus size={21} /></div>
          <div><h3 className="font-semibold">Profile picture</h3><p className="mt-1 text-xs">Your photo appears in the dashboard header and workspace profile areas.</p></div>
        </div>
        <div className="geo-profile-upload-row">
          <ProfileAvatar name={user?.full_name} image={profileImage} className="geo-settings-profile-photo" />
          <div className="min-w-0 flex-1">
            <p className="geo-profile-upload-name">{user?.full_name || 'GEO NEXUS AI User'}</p>
            <p className="geo-profile-upload-email">{user?.email || ''}</p>
            <p className="geo-profile-upload-hint">PNG, JPG, WEBP or GIF Ã‚Â· Maximum 2 MB</p>
            <div className="mt-3 flex flex-wrap gap-2">
              <label className="geo-settings-primary-button">
                <ImagePlus size={15} /> Upload picture
                <input type="file" accept="image/png,image/jpeg,image/webp,image/gif" onChange={handlePhotoUpload} className="sr-only" />
              </label>
              {profileImage && <button type="button" onClick={handlePhotoRemove} className="geo-settings-secondary-button"><Trash2 size={14} /> Remove</button>}
            </div>
          </div>
        </div>
        {photoMessage && <p role="status" className="geo-settings-success">{photoMessage}</p>}
        {photoError && <p role="alert" className="geo-settings-error">{photoError}</p>}
      </section>

      <section className="geo-settings-panel rounded-2xl p-5 md:p-6">
        <div className="mb-5 flex items-center gap-3">
          <div className="geo-settings-icon"><Palette size={21} /></div>
          <div><h3 className="font-semibold">Workspace appearance</h3><p className="mt-1 text-xs">Choose the look that feels comfortable. Your choice is saved on this device.</p></div>
        </div>
        <div className="geo-theme-options" role="group" aria-label="Workspace color theme">
          <button type="button" aria-pressed={theme === 'dark'} onClick={() => onThemeChange('dark')} className={`geo-theme-option ${theme === 'dark' ? 'is-selected' : ''}`}>
            <span className="geo-theme-preview geo-theme-preview-dark"><Moon size={23} /></span>
            <span><strong>Dark mode</strong><small>Premium black & gold</small></span>
            {theme === 'dark' && <CheckCircle2 size={18} className="geo-theme-check" />}
          </button>
          <button type="button" aria-pressed={theme === 'light'} onClick={() => onThemeChange('light')} className={`geo-theme-option ${theme === 'light' ? 'is-selected' : ''}`}>
            <span className="geo-theme-preview geo-theme-preview-light"><Sun size={23} /></span>
            <span><strong>Light mode</strong><small>Bright, easy-to-read workspace</small></span>
            {theme === 'light' && <CheckCircle2 size={18} className="geo-theme-check" />}
          </button>
        </div>
      </section>

      <section className="geo-settings-panel rounded-2xl p-5 md:p-6">
        <div className="mb-6 flex items-center gap-3">
          <div className="geo-settings-icon"><UserRound size={22} /></div>
          <div><h3 className="font-semibold">Account overview</h3><p className="mt-1 text-xs text-gray-500">Your registered account information</p></div>
        </div>

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <AccountInfo icon={Fingerprint} label="User ID" value={user?.id ?? 'Ã¢â‚¬â€'} />
          <AccountInfo icon={UserCircle} label="Full name" value={user?.full_name || 'Ã¢â‚¬â€'} />
          <AccountInfo icon={AtSign} label="Email address" value={user?.email || 'Ã¢â‚¬â€'} />
          <AccountInfo icon={ShieldCheck} label="Assigned role" value={user?.role || 'Ã¢â‚¬â€'} />
          <AccountInfo icon={CheckCircle2} label="Account status" value={accountStatus} />
          <AccountInfo icon={Fingerprint} label="Email verification" value={verificationStatus} />
        </div>
      </section>

      <section className="geo-settings-panel rounded-2xl p-5 md:p-6">
        <div className="mb-6 flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-cyan-400/10 text-cyan-300"><UserRound size={22} /></div>
          <div><h3 className="font-semibold">Edit profile</h3><p className="mt-1 text-xs text-gray-500">Update the name associated with your account</p></div>
        </div>

        <form onSubmit={handleProfileSave} className="max-w-2xl space-y-5">
          <div>
            <label className="mb-2 block text-xs font-medium text-gray-300">Full name</label>
            <input
              type="text"
              required
              minLength={2}
              maxLength={150}
              value={fullName}
              onChange={(event) => setFullName(event.target.value)}
              placeholder="Enter your full name"
              className="h-12 w-full rounded-xl border border-white/10 bg-black/20 px-4 text-sm text-white outline-none transition placeholder:text-gray-600 focus:border-violet-400/50"
            />
          </div>

          <div>
            <label className="mb-2 block text-xs font-medium text-gray-300">Email address</label>
            <input
              type="email"
              value={user?.email || ''}
              readOnly
              className="h-12 w-full cursor-not-allowed rounded-xl border border-white/[0.06] bg-white/[0.025] px-4 text-sm text-gray-500 outline-none"
            />
            <p className="mt-2 text-[10px] text-gray-600">Your registered email address is read-only.</p>
          </div>

          {profileMessage && <StatusMessage type="success" message={profileMessage} />}
          {profileError && <StatusMessage type="error" message={profileError} />}

          <button type="submit" disabled={savingProfile} className="geo-settings-primary-button h-11">
            {savingProfile ? <LoaderCircle size={15} className="animate-spin" /> : <Save size={15} />}
            {savingProfile ? 'Saving profile...' : 'Save profile'}
          </button>
        </form>
      </section>

      <section className="geo-settings-panel rounded-2xl p-5 md:p-6">
        <div className="mb-6 flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-purple-500/15 text-purple-300"><KeyRound size={22} /></div>
          <div><h3 className="font-semibold">Change password</h3><p className="mt-1 text-xs text-gray-500">Confirm your current password before setting a new one</p></div>
        </div>

        <form onSubmit={handlePasswordChange} className="max-w-2xl space-y-5">
          <PasswordField
            label="Current password"
            value={currentPassword}
            onChange={setCurrentPassword}
            visible={showCurrentPassword}
            onToggle={() => setShowCurrentPassword((value) => !value)}
            placeholder="Enter your current password"
          />
          <PasswordField
            label="New password"
            value={newPassword}
            onChange={setNewPassword}
            visible={showNewPassword}
            onToggle={() => setShowNewPassword((value) => !value)}
            placeholder="Enter your new password"
          />
          <div>
            <label className="mb-2 block text-xs font-medium text-gray-300">Confirm new password</label>
            <input
              type="password"
              required
              minLength={8}
              maxLength={128}
              value={confirmPassword}
              onChange={(event) => setConfirmPassword(event.target.value)}
              placeholder="Re-enter your new password"
              className="h-12 w-full rounded-xl border border-white/10 bg-black/20 px-4 text-sm text-white outline-none transition placeholder:text-gray-600 focus:border-violet-400/50"
            />
          </div>

          <p className="text-[10px] leading-5 text-gray-500">Use at least 8 characters. Your current password is required to authorize this change.</p>

          {passwordMessage && <StatusMessage type="success" message={passwordMessage} />}
          {passwordError && <StatusMessage type="error" message={passwordError} />}

          <button type="submit" disabled={changingPassword} className="geo-settings-secondary-button h-11">
            {changingPassword ? <LoaderCircle size={15} className="animate-spin" /> : <LockKeyhole size={15} />}
            {changingPassword ? 'Changing password...' : 'Update password'}
          </button>
        </form>
      </section>

      <div className="geo-settings-security-note flex items-start gap-3 rounded-xl border p-4">
        <ShieldCheck size={18} className="mt-0.5 shrink-0 text-emerald-300" />
        <p className="text-xs leading-6 text-gray-400">Your profile and password updates are processed by the authenticated GEO NEXUS AI backend. Your password is never displayed or stored in this page.</p>
      </div>
    </div>
  )
}

function AccountInfo({ icon: Icon, label, value }) {
  return (
    <div className="rounded-xl border border-white/[0.07] bg-white/[0.025] p-4">
      <div className="flex items-center gap-2 text-[10px] uppercase tracking-wider text-gray-500"><Icon size={14} className="text-violet-300" />{label}</div>
      <p className="mt-3 break-words text-sm font-semibold capitalize text-gray-200">{String(value)}</p>
    </div>
  )
}

function PasswordField({ label, value, onChange, visible, onToggle, placeholder }) {
  return (
    <div>
      <label className="mb-2 block text-xs font-medium text-gray-300">{label}</label>
      <div className="flex h-12 items-center gap-3 rounded-xl border border-white/10 bg-black/20 px-4 transition focus-within:border-violet-400/50">
        <LockKeyhole size={16} className="shrink-0 text-violet-300" />
        <input
          type={visible ? 'text' : 'password'}
          required
          minLength={label === 'Current password' ? 1 : 8}
          maxLength={128}
          value={value}
          onChange={(event) => onChange(event.target.value)}
          placeholder={placeholder}
          className="h-full w-full bg-transparent text-sm text-white outline-none placeholder:text-gray-600"
        />
        <button type="button" onClick={onToggle} className="text-gray-500 transition hover:text-violet-300" aria-label={visible ? 'Hide password' : 'Show password'}>
          {visible ? <EyeOff size={17} /> : <Eye size={17} />}
        </button>
      </div>
    </div>
  )
}

function StatusMessage({ type, message }) {
  const success = type === 'success'
  return (
    <div role={success ? 'status' : 'alert'} className={`flex items-start gap-2 rounded-xl border p-3 text-xs leading-5 ${success ? 'border-emerald-400/20 bg-emerald-500/[0.07] text-emerald-200' : 'border-red-400/20 bg-red-500/[0.07] text-red-200'}`}>
      {success ? <CheckCircle2 size={16} className="mt-0.5 shrink-0" /> : <AlertCircle size={16} className="mt-0.5 shrink-0" />}
      <span>{message}</span>
    </div>
  )
}

/* ---------------- DOCUMENT ANALYSIS ---------------- */

function DocumentAnalysis() {
  const [selectedFile, setSelectedFile] = useState(null)
  const [analysis, setAnalysis] = useState(null)
  const [error, setError] = useState('')
  const [isAnalyzing, setIsAnalyzing] = useState(false)
  const [isDownloading, setIsDownloading] = useState(false)
  const [dragActive, setDragActive] = useState(false)

  const chooseFile = (file) => {
    setError('')
    setAnalysis(null)
    if (!file) { setSelectedFile(null); return }

    if (!/\.(pdf|png|jpe?g|tiff?)$/i.test(file.name)) {
      setSelectedFile(null)
      setError('Please select a PDF, PNG, JPG or TIFF file.')
      return
    }
    if (file.size > 10 * 1024 * 1024) {
      setSelectedFile(null)
      setError('The selected file exceeds the 10 MB upload limit.')
      return
    }
    setSelectedFile(file)
  }

  const handleAnalyze = async () => {
    if (!selectedFile) { setError('Choose a geological document before starting analysis.'); return }
    const token = getToken()
    if (!token) { setError('Your session has expired. Please sign in again.'); return }

    setIsAnalyzing(true)
    setError('')
    setAnalysis(null)

    try {
      const formData = new FormData()
      formData.append('file', selectedFile)
      const response = await fetch(`${API_BASE_URL}/analyze-document`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
        body: formData,
      })
      const data = await readResponse(response)
      if (!response.ok) throw new Error(data.detail || 'Document analysis failed.')
      localStorage.setItem('geo_nexus_latest_analysis', JSON.stringify(data))
      setAnalysis(data)
    } catch (err) {
      setError(err.message || 'Unable to connect to the backend.')
    } finally {
      setIsAnalyzing(false)
    }
  }

  const handleDownload = async () => {
    if (!analysis?.report_download_url) return
    const token = getToken()
    if (!token) { setError('Please sign in again.'); return }

    setIsDownloading(true)
    setError('')
    try {
      const response = await fetch(`${API_BASE_URL}${analysis.report_download_url}`, {
        headers: { Authorization: `Bearer ${token}` },
      })
      if (!response.ok) {
        const data = await readResponse(response)
        throw new Error(data.detail || 'Unable to download report.')
      }
      const blob = await response.blob()
      const url = window.URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `GEO_NEXUS_AI_Report_${analysis.report_id || 'generated'}.pdf`
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.URL.revokeObjectURL(url)
    } catch (err) {
      setError(err.message || 'Report download failed.')
    } finally {
      setIsDownloading(false)
    }
  }

  const details = analysis?.geological_information || {}
  const detailItems = [
    { label: 'Location', value: details.location, icon: MapPin },
    { label: 'Mineral', value: details.mineral, icon: Layers },
    { label: 'Survey date', value: details.survey_date, icon: CalendarDays },
    { label: 'Borehole ID', value: details.borehole_id, icon: Fingerprint },
    { label: 'Depth', value: details.depth, icon: Activity },
    { label: 'Rock type', value: details.rock_type, icon: Mountain },
    { label: 'Formation', value: details.formation, icon: Globe2 },
    { label: 'Latitude', value: details.latitude, icon: MapPin },
    { label: 'Longitude', value: details.longitude, icon: MapPin },
  ].filter((item) => item.value !== null && item.value !== undefined && item.value !== '')

  const aiAnalysis = analysis?.ai_analysis || null
  const aiSummary = aiAnalysis?.summary?.summary || ''
  const aiEntities = aiAnalysis?.entities || {}
  const aiGraph = aiAnalysis?.knowledge_graph || {}
  const aiRelationships = Array.isArray(aiGraph.relationships) ? aiGraph.relationships : []
  const aiInsights = Array.isArray(aiAnalysis?.insights?.insights)
    ? aiAnalysis.insights.insights
    : []

  const entityGroups = [
    { label: 'Borehole IDs', values: aiEntities.borehole_ids || [] },
    { label: 'Minerals', values: aiAnalysis?.nlp_analysis?.identified_keywords?.minerals || [] },
    { label: 'Locations', values: aiEntities.locations || [] },
    { label: 'Depth measurements', values: aiEntities.depths || [] },
    { label: 'Geological formations', values: aiEntities.formations || [] },
    {
      label: 'Coordinates',
      values: [
        aiEntities.coordinates?.latitude ? `Latitude: ${aiEntities.coordinates.latitude}` : null,
        aiEntities.coordinates?.longitude ? `Longitude: ${aiEntities.coordinates.longitude}` : null,
      ].filter(Boolean),
    },
  ].filter((group) => Array.isArray(group.values) && group.values.length > 0)

  return (
    <div className="geo-page geo-doc-page space-y-7">
      <section className="geo-doc-hero geo-doc-illustrated-hero">
        <div className="geo-doc-orb geo-doc-orb-one" />
        <div className="geo-doc-orb geo-doc-orb-two" />
        <div className="geo-doc-hero-content">
          <div className="geo-doc-eyebrow"><ScanSearch size={14} /> GEO NEXUS INTELLIGENCE / DOCUMENT LAB</div>
          <h2>Geological <span>Document Analysis</span></h2>
          <p>Transform geological reports and scanned records into structured data, AI-assisted observations and connected geological knowledge.</p>
          <div className="geo-doc-hero-tags">
            <span><ShieldCheck size={13} /> Secure processing</span>
            <span><Sparkles size={13} /> AI-assisted insights</span>
            <span><Network size={13} /> Knowledge extraction</span>
          </div>
        </div>
        <div className="geo-doc-hero-art" aria-hidden="true">
          <div className="geo-doc-orbit geo-doc-orbit-a" />
          <div className="geo-doc-orbit geo-doc-orbit-b" />
          <div className="geo-doc-art-icon"><FileSearch size={52} /></div>
          <span className="geo-doc-art-dot dot-a" />
          <span className="geo-doc-art-dot dot-b" />
          <span className="geo-doc-art-dot dot-c" />
        </div>
      </section>

      <section className="geo-doc-overview">
        <div className="geo-doc-overview-card">
          <span className="geo-doc-overview-icon purple"><FileText size={19} /></span>
          <div><p>Accepted formats</p><strong>PDF ? PNG ? JPG ? TIFF</strong></div>
        </div>
        <div className="geo-doc-overview-card">
          <span className="geo-doc-overview-icon cyan"><UploadCloud size={19} /></span>
          <div><p>Maximum file size</p><strong>10 MB per file</strong></div>
        </div>
        <div className="geo-doc-overview-card">
          <span className="geo-doc-overview-icon green"><ShieldCheck size={19} /></span>
          <div><p>Processing</p><strong>Authenticated session</strong></div>
        </div>
      </section>


      <section className="geo-doc-format-showcase" aria-label="Supported document formats">
        <div className="geo-doc-format-intro">
          <span className="geo-doc-format-kicker">SUPPORTED FILE TYPES</span>
          <strong>Bring your geological records</strong>
          <p>One intelligent workspace for reports, scans and image records.</p>
        </div>
        <div className="geo-doc-format-list">
          <div className="geo-doc-format-card pdf">
            <span className="geo-doc-format-logo"><b>PDF</b></span>
            <strong>PDF</strong><small>Reports</small>
          </div>
          <div className="geo-doc-format-card png">
            <span className="geo-doc-format-logo"><b>PNG</b></span>
            <strong>PNG</strong><small>Scanned images</small>
          </div>
          <div className="geo-doc-format-card jpg">
            <span className="geo-doc-format-logo"><b>JPG</b></span>
            <strong>JPG</strong><small>Photographs</small>
          </div>
          <div className="geo-doc-format-card tiff">
            <span className="geo-doc-format-logo"><b>TIFF</b></span>
            <strong>TIFF</strong><small>High-res scans</small>
          </div>
        </div>
      </section>

      <section className="geo-doc-workspace">
        <div className="geo-doc-panel geo-doc-upload-panel">
          <div className="geo-doc-section-heading">
            <div className="geo-doc-heading-icon"><UploadCloud size={21} /></div>
            <div><h3>Upload a geological document</h3><p>Start a new document intelligence analysis</p></div>
            <span className="geo-doc-step">01</span>
          </div>

          <label
            onDragOver={(event) => { event.preventDefault(); setDragActive(true) }}
            onDragLeave={() => setDragActive(false)}
            onDrop={(event) => { event.preventDefault(); setDragActive(false); chooseFile(event.dataTransfer.files?.[0]) }}
            className={`geo-doc-dropzone ${dragActive ? 'is-dragging' : ''} ${selectedFile ? 'has-file' : ''}`}
          >
            <input
              type="file"
              accept=".pdf,.png,.jpg,.jpeg,.tif,.tiff"
              className="hidden"
              onChange={(event) => chooseFile(event.target.files?.[0])}
            />
            <div className="geo-doc-upload-illustration">
              {selectedFile ? <FileText size={31} /> : <UploadCloud size={32} />}
            </div>
            <strong>{selectedFile ? selectedFile.name : 'Drop your document here'}</strong>
            <span>{selectedFile ? `${(selectedFile.size / 1048576).toFixed(2)} MB ? Ready for analysis` : 'Drag and drop your file, or click to browse'}</span>
            <small>PDF, PNG, JPG or TIFF <i /> Maximum 10 MB</small>
          </label>

          {selectedFile && (
            <div className="geo-doc-selected-file">
              <div className="geo-doc-file-icon"><FileText size={20} /></div>
              <div className="geo-doc-file-meta"><strong>{selectedFile.name}</strong><span>{(selectedFile.size / 1048576).toFixed(2)} MB ? File validated</span></div>
              <button type="button" onClick={() => chooseFile(null)} aria-label="Remove selected file">Remove</button>
            </div>
          )}

          <div className="geo-doc-upload-actions">
            <button type="button" onClick={handleAnalyze} disabled={!selectedFile || isAnalyzing} className="geo-doc-primary-btn">
              {isAnalyzing ? <><LoaderCircle size={17} className="animate-spin" /> Analysing document...</> : <><ScanSearch size={17} /> Start intelligent analysis <ArrowRight size={16} /></>}
            </button>
            <p><ShieldCheck size={13} /> Your authenticated session securely submits this document to GEO NEXUS AI.</p>
          </div>
        </div>

        <div className="geo-doc-panel geo-doc-result-panel">
          <div className="geo-doc-section-heading">
            <div className="geo-doc-heading-icon cyan"><ScanSearch size={21} /></div>
            <div><h3>Analysis workspace</h3><p>Document processing and extraction results</p></div>
            <span className="geo-doc-step">02</span>
          </div>

          {!analysis && !isAnalyzing && (
            <div className="geo-doc-empty">
              <div className="geo-doc-empty-art"><FileSearch size={37} /></div>
              <strong>Ready to discover geological insights</strong>
              <p>Your extracted information, validation status and AI results will appear here after analysis.</p>
              <span className="geo-doc-empty-indicator"><i /> Awaiting document</span>
            </div>
          )}

          {isAnalyzing && (
            <div className="geo-doc-processing">
              <div className="geo-doc-processing-ring"><LoaderCircle size={35} className="animate-spin" /></div>
              <strong>Analysing geological document</strong>
              <p>Extracting information and preparing your intelligence report...</p>
              <div className="geo-doc-progress"><span /></div>
              <small>Please keep this page open while processing.</small>
            </div>
          )}

          {analysis && (
            <div className="geo-doc-result-content">
              <div className="geo-doc-analysed-file">
                <div className="geo-doc-file-icon"><FileText size={21} /></div>
                <div><small>ANALYSED DOCUMENT</small><strong>{analysis.filename || 'Geological document'}</strong></div>
                <span className="geo-doc-success-pill"><i /> Complete</span>
              </div>

              <div className="geo-doc-result-heading"><h4>Extracted geological information</h4><span>{detailItems.length} fields found</span></div>
              {detailItems.length > 0 ? (
                <div className="geo-doc-detail-grid">
                  {detailItems.map((item) => {
                    const Icon = item.icon
                    return <div key={item.label} className="geo-doc-detail-card"><span><Icon size={14} /> {item.label}</span><strong>{String(item.value)}</strong></div>
                  })}
                </div>
              ) : <p className="geo-doc-muted">No structured geological fields were returned.</p>}

              {analysis.ocr?.used && (
                <div className="geo-doc-notice warning">
                  <strong>OCR quality: {analysis.ocr.quality}{analysis.ocr.mean_confidence != null && ` (${analysis.ocr.mean_confidence}% confidence)`}</strong>
                  <p>{Array.isArray(analysis.ocr.pages) ? analysis.ocr.pages.filter((page) => page.method === 'ocr').length : 0} of {analysis.ocr.page_count} page(s) read by OCR. Verify values against the original.</p>
                </div>
              )}

              <div className="geo-doc-notice success">
                <strong><ShieldCheck size={16} /> Validation: {analysis.validation_status || 'Completed'}</strong>
                {analysis.validation_issues?.length > 0
                  ? <ul>{analysis.validation_issues.map((issue, index) => <li key={index}>{String(issue)}</li>)}</ul>
                  : <p>No validation issues were reported.</p>}
              </div>

              <section className="geo-doc-insight-card summary">
                <div className="geo-doc-insight-heading"><Sparkles size={18} /><h4>AI Document Summary</h4></div>
                {aiSummary
                  ? <><p>{aiSummary}</p><div className="geo-doc-chip-row"><span>{aiAnalysis.summary.summary_sentence_count ?? 0} summary sentences</span><span>{aiAnalysis.summary.total_sentences ?? 0} source sentences</span></div></>
                  : <p>{aiAnalysis ? 'The AI service did not return a document summary for this file.' : 'AI analysis data was not included in the response. The existing document extraction and report are still available.'}</p>}
              </section>

              <section className="geo-doc-insight-card entities">
                <div className="geo-doc-insight-heading"><Fingerprint size={18} /><h4>Recognized Geological Entities</h4></div>
                {entityGroups.length > 0 ? (
                  <div className="geo-doc-entity-grid">
                    {entityGroups.map((group) => <div key={group.label}><small>{group.label}</small><div>{group.values.map((value, index) => <span key={`${group.label}-${index}`}>{String(value)}</span>)}</div></div>)}
                  </div>
                ) : <p>No recognized entities were returned by the AI analysis.</p>}
              </section>

              <section className="geo-doc-insight-card relationships">
                <div className="geo-doc-insight-heading"><Network size={18} /><h4>Geological Relationships</h4></div>
                <div className="geo-doc-chip-row"><span>{aiGraph.total_nodes ?? 0} graph nodes</span><span>{aiGraph.total_relationships ?? aiRelationships.length} relationships</span></div>
                {aiRelationships.length > 0
                  ? <div className="geo-doc-relationship-list">{aiRelationships.map((relationship, index) => <div key={`relationship-${index}`}><strong>{relationship.subject || 'Unknown entity'}</strong><span>{String(relationship.relation || 'related_to').replaceAll('_', ' ')}</span><strong>{relationship.object || 'Unknown entity'}</strong></div>)}</div>
                  : <p>No geological relationships were identified in this document.</p>}
                <small className="geo-doc-disclaimer">These are candidate relationships extracted from the document, not independently verified geological conclusions.</small>
              </section>

              <section className="geo-doc-insight-card insights">
                <div className="geo-doc-insight-heading"><Sparkles size={18} /><h4>Geological Insights</h4><span>{aiInsights.length} insights</span></div>
                {aiInsights.length > 0
                  ? <ul>{aiInsights.map((insight, index) => <li key={`insight-${index}`}><i>{index + 1}</i>{String(insight)}</li>)}</ul>
                  : <p>No geological insights were returned by the AI analysis.</p>}
              </section>

              <div className="geo-doc-download">
                <div><strong>Analysis report generated</strong><span>Report ID: {analysis.report_id || 'Generated'}</span></div>
                <button type="button" onClick={handleDownload} disabled={isDownloading || !analysis.report_download_url}>
                  {isDownloading ? <LoaderCircle size={15} className="animate-spin" /> : <Download size={15} />}
                  {isDownloading ? 'Downloading...' : 'Download PDF'}
                </button>
              </div>
            </div>
          )}
        </div>
      </section>

      {error && <div role="alert" className="geo-doc-error"><AlertCircle size={18} /><span>{error}</span></div>}
    </div>
  )
}

/* ---------------- REPORTS MODULE ---------------- */

function Reports() {
  const [reports, setReports] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [downloadingId, setDownloadingId] = useState(null)

  const fetchReports = async () => {
    const token = getToken()
    if (!token) { setError('Your session has expired. Please sign in again.'); setLoading(false); return }
    setLoading(true)
    setError('')
    try {
      const response = await fetch(`${API_BASE_URL}/reports`, { headers: { Authorization: `Bearer ${token}` } })
      const data = await readResponse(response)
      if (!response.ok) throw new Error(data.detail || 'Unable to retrieve reports.')
      setReports(Array.isArray(data.reports) ? data.reports : [])
    } catch (err) {
      setError(err.message || 'Unable to connect to the reports service.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { void Promise.resolve().then(() => fetchReports()) }, [])

  const handleDownload = async (report) => {
    const token = getToken()
    if (!token || !report.report_id) { setError('The report cannot be downloaded. Please check your session and report ID.'); return }
    setDownloadingId(report.report_id)
    setError('')
    try {
      const path = report.report_download_url || `/download-report/${report.report_id}`
      const response = await fetch(`${API_BASE_URL}${path}`, { headers: { Authorization: `Bearer ${token}` } })
      if (!response.ok) {
        const data = await readResponse(response)
        throw new Error(data.detail || 'Unable to download this report.')
      }
      const blob = await response.blob()
      const url = window.URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `GEO_NEXUS_AI_Report_${report.report_id}.pdf`
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.URL.revokeObjectURL(url)
    } catch (err) {
      setError(err.message || 'Report download failed.')
    } finally {
      setDownloadingId(null)
    }
  }

  const validatedCount = reports.filter((report) => String(report.validation_status || '').toLowerCase() === 'passed').length
  const formatDate = (value) => {
    if (!value) return 'Date unavailable'
    const date = new Date(value)
    return Number.isNaN(date.getTime()) ? 'Date unavailable' : date.toLocaleString()
  }

  return (
    <div className="geo-page geo-premium-page mx-auto max-w-7xl space-y-7">
      <section className="geo-premium-hero geo-illustrated-hero geo-reports-art">
        <div className="geo-premium-hero-art" aria-hidden="true">
          <img src="/geo-mountain-sunrise.svg" alt="" />
        </div>
        <div className="geo-premium-eyebrow"><FileBarChart size={14} /> GEOLOGICAL REPORT MANAGEMENT</div>
        <div className="geo-premium-hero-copy">
          <h2>Reports <span>Library</span></h2>
          <p>Every geological insight, organized and ready to explore. Review validation results and download your generated PDF reports.</p>
        </div>
        <div className="geo-premium-hero-foot"><span>GEO NEXUS AI</span><i /> <span>INTELLIGENCE ARCHIVE</span></div>
      </section>

      <div className="geo-report-summary">
        <article className="geo-premium-stat">
          <span className="geo-premium-stat-icon"><FileBarChart size={19} /></span>
          <div><p>Total reports</p><strong>{loading ? 'Ã¢â‚¬â€' : reports.length}</strong><small>Generated analysis documents</small></div>
        </article>
        <article className="geo-premium-stat">
          <span className="geo-premium-stat-icon is-success"><CheckCircle2 size={19} /></span>
          <div><p>Successfully validated</p><strong>{loading ? 'Ã¢â‚¬â€' : validatedCount}</strong><small>Reports marked as passed</small></div>
        </article>
      </div>

      <section className="geo-premium-section">
        <div className="geo-premium-section-heading">
          <div><span className="geo-premium-section-kicker">YOUR DOCUMENTS</span><h3>Generated report history</h3><p>Reports retrieved securely from the GEO NEXUS AI backend.</p></div>
          <button onClick={fetchReports} disabled={loading} className="geo-premium-refresh">
            {loading ? <LoaderCircle size={15} className="animate-spin" /> : <RefreshCw size={15} />}
            {loading ? 'Refreshing...' : 'Refresh reports'}
          </button>
        </div>

        {error && <div role="alert" className="geo-premium-alert"><AlertCircle size={18} /><span>{error}</span></div>}
        {loading && <div className="geo-premium-empty"><LoaderCircle className="animate-spin" size={24} /><p>Loading your report archive...</p></div>}
        {!loading && !error && reports.length === 0 && <div className="geo-premium-empty"><span className="geo-pdf-empty"><FileText size={27} /></span><h4>No reports available yet</h4><p>Analyze a geological document. Your generated reports will appear here.</p></div>}

        {!loading && reports.length > 0 && (
          <div className="geo-report-grid">
            {reports.map((report) => {
              const details = report.geological_information || {}
              const passed = String(report.validation_status || '').toLowerCase() === 'passed'
              const isDownloading = downloadingId === report.report_id
              return (
                <article key={report.report_id || report.id} className="geo-report-card">
                  <div className="geo-report-card-top">
                    <div className="geo-pdf-mark"><FileText size={25} /><span>PDF</span></div>
                    <span className={`geo-report-status ${passed ? 'passed' : 'pending'}`}><i />{report.validation_status || 'Not specified'}</span>
                  </div>
                  <div className="geo-report-card-title">
                    <h4>{report.filename || 'Geological Analysis Report'}</h4>
                    <p>Saved {formatDate(report.created_at)}</p>
                  </div>
                  <div className="geo-report-id">REPORT <strong>#{report.id ?? 'Ã¢â‚¬â€'}</strong></div>
                  <div className="geo-report-details">
                    {[['Location', details.location], ['Mineral', details.mineral], ['Borehole ID', details.borehole_id], ['Depth', details.depth]].map(([label, value]) => (
                      <div key={label}><span>{label}</span><strong>{value || 'Not available'}</strong></div>
                    ))}
                  </div>
                  <button onClick={() => handleDownload(report)} disabled={isDownloading} className="geo-report-download">
                    {isDownloading ? <LoaderCircle size={16} className="animate-spin" /> : <Download size={16} />}
                    {isDownloading ? 'Preparing PDF...' : 'Download PDF'}
                    {!isDownloading && <ArrowRight size={15} />}
                  </button>
                  {report.report_id && <p className="geo-report-technical-id">ID: {report.report_id}</p>}
                </article>
              )
            })}
          </div>
        )}
      </section>
    </div>
  )
}

/* ---------------- KNOWLEDGE GRAPH ---------------- */


/* ---------------- KNOWLEDGE GRAPH ---------------- */

function KnowledgeGraph() {
  const [analysis, setAnalysis] = useState(null)
  const [selectedNodeId, setSelectedNodeId] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [mineralImage, setMineralImage] = useState('')
  const [imageLoading, setImageLoading] = useState(false)

  const fetchLatestAnalysis = async () => {
    const token = getToken()

    if (!token) {
      setError('Your session has expired. Please sign in again.')
      setLoading(false)
      return
    }

    setLoading(true)
    setError('')

    try {
      const response = await fetch(`${API_BASE_URL}/analysis/latest`, {
        headers: { Authorization: `Bearer ${token}` },
      })

      const data = await readResponse(response)

      if (response.status === 404) {
        setAnalysis(null)
        setSelectedNodeId('')
        return
      }

      if (!response.ok) {
        throw new Error(data.detail || 'Unable to retrieve the latest analysis.')
      }

      setAnalysis(data)
      setSelectedNodeId('')
      localStorage.setItem('geo_nexus_latest_analysis', JSON.stringify(data))
    } catch (err) {
      setError(err.message || 'Unable to connect to the backend.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void fetchLatestAnalysis()
    }, 0)

    return () => window.clearTimeout(timer)
  }, [])

  const rawNodes = Array.isArray(analysis?.ai_analysis?.knowledge_graph?.nodes)
    ? analysis.ai_analysis.knowledge_graph.nodes
    : []

  const rawRelationships = Array.isArray(analysis?.ai_analysis?.knowledge_graph?.relationships)
    ? analysis.ai_analysis.knowledge_graph.relationships
    : []

  const graphNodes = rawNodes.map((node, index) => ({
    id: String(node.id ?? node.name ?? node.value ?? `entity-${index + 1}`),
    label: String(node.label ?? node.name ?? node.id ?? node.value ?? `Entity ${index + 1}`),
    type: String(node.type ?? node.entity_type ?? 'Geological entity'),
    description: node.description ? String(node.description) : '',
  }))

  const nodeLookup = new Map(
    graphNodes.map((node) => [node.id.toLowerCase(), node])
  )

  rawRelationships.forEach((relationship) => {
    ;[relationship.subject, relationship.object].forEach((endpoint) => {
      if (endpoint === null || endpoint === undefined || String(endpoint).trim() === '') return

      const id = String(endpoint)

      if (!nodeLookup.has(id.toLowerCase())) {
        const inferredNode = {
          id,
          label: id,
          type: 'Referenced entity',
          description: '',
        }

        graphNodes.push(inferredNode)
        nodeLookup.set(id.toLowerCase(), inferredNode)
      }
    })
  })

  const graphRelationships = rawRelationships.map((relationship, index) => ({
    id: `relationship-${index}`,
    subject: String(relationship.subject ?? ''),
    relation: String(relationship.relation ?? 'related_to').replaceAll('_', ' '),
    object: String(relationship.object ?? ''),
  })).filter((relationship) => relationship.subject && relationship.object)

  const graphWidth = 1000
  const graphHeight = 680
  const centerX = graphWidth / 2
  const centerY = graphHeight / 2
  const orbitRadius = Math.min(300, Math.max(170, 100 + graphNodes.length * 12))

  const positionedNodes = graphNodes.map((node, index) => {
    const angle =
      (Math.PI * 2 * index) / Math.max(graphNodes.length, 1) - Math.PI / 2

    return {
      ...node,
      x: centerX + Math.cos(angle) * orbitRadius,
      y: centerY + Math.sin(angle) * orbitRadius,
    }
  })

  const positionedLookup = new Map(
    positionedNodes.map((node) => [node.id.toLowerCase(), node])
  )

  const activeNode =
    positionedNodes.find((node) => node.id === selectedNodeId) ||
    positionedNodes[0] ||
    null

  const connectedRelationships = activeNode
    ? graphRelationships.filter((relationship) =>
        relationship.subject.toLowerCase() === activeNode.id.toLowerCase() ||
        relationship.object.toLowerCase() === activeNode.id.toLowerCase()
      )
    : []

  const documentName = analysis?.filename || 'No document available'
  const graphAvailable = Boolean(analysis?.ai_analysis?.knowledge_graph)

  const truncate = (value, max = 18) => {
    const text = String(value)
    return text.length > max ? `${text.slice(0, max - 1)}Ã¢â‚¬Â¦` : text
  }

  // Retrieve a specimen image matching the selected geological entity.
  const activeNodeId = activeNode?.id
  const activeNodeLabel = activeNode?.label

  useEffect(() => {
    let cancelled = false

    const timer = window.setTimeout(() => {
      if (!activeNodeId || !activeNodeLabel) {
        setMineralImage('')
        setImageLoading(false)
        return
      }

      const loadMineralImage = async () => {
        setMineralImage('')
        setImageLoading(true)

        try {
          const searchTerm = `${activeNodeLabel} mineral geological specimen`

          const url =
            `https://commons.wikimedia.org/w/api.php?action=query` +
            `&generator=search` +
            `&gsrsearch=${encodeURIComponent(searchTerm)}` +
            `&gsrnamespace=6&gsrlimit=1` +
            `&prop=imageinfo&iiprop=url&iiurlwidth=800` +
            `&format=json&origin=*`

          const response = await fetch(url)

          if (!response.ok) {
            throw new Error('Image search unavailable')
          }

          const data = await response.json()
          const pages = Object.values(data?.query?.pages || {})
          const imageUrl = pages[0]?.imageinfo?.[0]?.thumburl ||
            pages[0]?.imageinfo?.[0]?.url ||
            ''

          if (!cancelled) {
            setMineralImage(imageUrl)
          }
        } catch {
          if (!cancelled) setMineralImage('')
        } finally {
          if (!cancelled) setImageLoading(false)
        }
      }

      void loadMineralImage()
    }, 0)

    return () => {
      cancelled = true
      window.clearTimeout(timer)
    }
  }, [activeNodeId, activeNodeLabel])

  return (
    <div className="mx-auto max-w-[1500px] space-y-7 text-[#F4EBDD]">

      {/* PAGE HEADER */}
      <section className="geo-illustrated-hero geo-knowledge-art relative overflow-hidden rounded-3xl border border-[#D6AD55]/30 bg-gradient-to-br from-[#211B10] via-[#11100D] to-[#090909] p-7 md:p-9">
        <div className="absolute -right-16 -top-20 h-64 w-64 rounded-full border border-[#D6AD55]/10" />
        <div className="absolute -right-5 -top-9 h-44 w-44 rounded-full border border-[#D6AD55]/10" />

        <div className="relative z-10">
          <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-[#D6AD55]/30 bg-[#D6AD55]/10 px-4 py-2 text-[10px] font-bold tracking-[0.2em] text-[#F3D58A]">
            <Network size={14} />
            GEOLOGICAL KNOWLEDGE DISCOVERY
          </div>

          <h2 className="text-3xl font-bold tracking-tight text-[#F3D58A] md:text-4xl">
            Knowledge Graph
          </h2>

          <p className="mt-3 max-w-3xl text-sm leading-7 text-[#B7AD9B]">
            Discover intelligent connections between minerals, geological
            formations, boreholes and locations through AI-powered analysis.
          </p>

          <div className="mt-6 flex flex-wrap gap-3">
            <div className="rounded-xl border border-[#D6AD55]/20 bg-black/40 px-4 py-3">
              <p className="text-[10px] uppercase tracking-widest text-[#998B70]">Entities</p>
              <p className="mt-1 text-xl font-bold text-[#F3D58A]">{graphNodes.length}</p>
            </div>

            <div className="rounded-xl border border-[#D6AD55]/20 bg-black/40 px-4 py-3">
              <p className="text-[10px] uppercase tracking-widest text-[#998B70]">Relationships</p>
              <p className="mt-1 text-xl font-bold text-[#F3D58A]">{graphRelationships.length}</p>
            </div>

            <div className="rounded-xl border border-[#D6AD55]/20 bg-black/40 px-4 py-3">
              <p className="text-[10px] uppercase tracking-widest text-[#998B70]">Source</p>
              <p className="mt-1 text-sm font-semibold text-[#F4EBDD]">
                {analysis ? 'Analysis loaded' : 'Awaiting data'}
              </p>
            </div>
          </div>
        </div>
      </section>

      {error && (
        <div role="alert" className="rounded-xl border border-red-500/30 bg-red-950/30 p-4 text-sm text-red-200">
          {error}
        </div>
      )}

      <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_350px]">

        {/* GRAPH PANEL */}
        <section className="overflow-hidden rounded-2xl border border-[#D6AD55]/20 bg-[#10100E] shadow-2xl">

          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#D6AD55]/15 px-5 py-5 md:px-7">
            <div>
              <p className="text-[10px] font-bold tracking-[0.2em] text-[#D6AD55]">
                INTERACTIVE ENTITY MAP
              </p>
              <h3 className="mt-1 text-lg font-semibold text-[#F4EBDD]">
                Geological Connections
              </h3>
            </div>

            <div className="flex gap-2 text-[10px]">
              <span className="rounded-full border border-[#D6AD55]/30 bg-[#D6AD55]/10 px-3 py-2 text-[#F3D58A]">
                {graphNodes.length} Nodes
              </span>
              <span className="rounded-full border border-[#D6AD55]/20 px-3 py-2 text-[#C4B18A]">
                {graphRelationships.length} Edges
              </span>
            </div>
          </div>

          {loading ? (
            <div className="flex min-h-[500px] items-center justify-center gap-3 text-sm text-[#B7AD9B]">
              <LoaderCircle className="animate-spin text-[#D6AD55]" />
              Loading geological knowledge graph...
            </div>
          ) : !analysis ? (
            <div className="flex min-h-[500px] flex-col items-center justify-center px-6 text-center">
              <Network size={45} className="text-[#D6AD55]" />
              <h3 className="mt-5 text-lg font-semibold text-[#F3D58A]">
                No geological analysis available
              </h3>
              <p className="mt-2 max-w-sm text-sm leading-6 text-[#928979]">
                Upload and analyze a geological document to generate your knowledge graph.
              </p>
            </div>
          ) : !graphAvailable || graphNodes.length === 0 ? (
            <div className="flex min-h-[500px] flex-col items-center justify-center px-6 text-center">
              <Network size={45} className="text-[#D6AD55]" />
              <h3 className="mt-5 text-lg font-semibold text-[#F3D58A]">
                Knowledge graph unavailable
              </h3>
              <p className="mt-2 max-w-md text-sm leading-6 text-[#928979]">
                This analysis does not contain graph nodes. Analyze a document
                with the AI knowledge-graph service enabled.
              </p>
            </div>
          ) : (
            <>
              <div className="m-4 overflow-x-auto rounded-xl border border-[#D6AD55]/15 bg-[#090909] md:m-6">
                <svg
                  viewBox={`0 0 ${graphWidth} ${graphHeight}`}
                  className="w-full min-w-[680px]"
                  role="img"
                  aria-label="Interactive geological knowledge graph"
                >
                  <defs>
                    <radialGradient id="goldGraphCore">
                      <stop offset="0%" stopColor="#D6AD55" stopOpacity="0.25" />
                      <stop offset="100%" stopColor="#D6AD55" stopOpacity="0.01" />
                    </radialGradient>

                    <filter id="goldNodeGlow">
                      <feGaussianBlur stdDeviation="5" result="blur" />
                      <feMerge>
                        <feMergeNode in="blur" />
                        <feMergeNode in="SourceGraphic" />
                      </feMerge>
                    </filter>
                  </defs>

                  <circle
                    cx={centerX}
                    cy={centerY}
                    r="330"
                    fill="none"
                    stroke="#D6AD55"
                    strokeOpacity="0.08"
                    strokeDasharray="5 10"
                  />

                  {graphRelationships.map((relationship) => {
                    const source = positionedLookup.get(relationship.subject.toLowerCase())
                    const target = positionedLookup.get(relationship.object.toLowerCase())

                    if (!source || !target) return null

                    const midX = (source.x + target.x) / 2
                    const midY = (source.y + target.y) / 2

                    return (
                      <g key={relationship.id}>
                        <line
                          x1={source.x}
                          y1={source.y}
                          x2={target.x}
                          y2={target.y}
                          stroke="#D6AD55"
                          strokeOpacity="0.4"
                          strokeWidth="2"
                        />

                        <rect
                          x={midX - 49}
                          y={midY - 11}
                          width="98"
                          height="22"
                          rx="7"
                          fill="#17130C"
                          stroke="#D6AD55"
                          strokeOpacity="0.5"
                        />

                        <text
                          x={midX}
                          y={midY + 3}
                          textAnchor="middle"
                          fill="#E4C77D"
                          fontSize="9"
                        >
                          {truncate(relationship.relation, 17)}
                        </text>
                      </g>
                    )
                  })}

                  <circle
                    cx={centerX}
                    cy={centerY}
                    r="125"
                    fill="url(#goldGraphCore)"
                  />

                  <circle
                    cx={centerX}
                    cy={centerY}
                    r="72"
                    fill="#17130C"
                    stroke="#D6AD55"
                    strokeWidth="2"
                  />

                  <circle
                    cx={centerX}
                    cy={centerY}
                    r="61"
                    fill="none"
                    stroke="#D6AD55"
                    strokeOpacity="0.4"
                    strokeDasharray="4 7"
                  />

                  <text
                    x={centerX}
                    y={centerY - 10}
                    textAnchor="middle"
                    fill="#F3D58A"
                    fontSize="12"
                    fontWeight="700"
                  >
                    GEO NEXUS
                  </text>

                  <text
                    x={centerX}
                    y={centerY + 11}
                    textAnchor="middle"
                    fill="#FFFFFF"
                    fontSize="13"
                    fontWeight="700"
                  >
                    AI GRAPH
                  </text>

                  <text
                    x={centerX}
                    y={centerY + 29}
                    textAnchor="middle"
                    fill="#B7AD9B"
                    fontSize="9"
                  >
                    {graphNodes.length} entities
                  </text>

                  {positionedNodes.map((node) => {
                    const isSelected = activeNode?.id === node.id

                    return (
                      <g
                        key={node.id}
                        role="button"
                        tabIndex="0"
                        aria-label={`Select ${node.label}, ${node.type}`}
                        onClick={() => setSelectedNodeId(node.id)}
                        onKeyDown={(event) => {
                          if (event.key === 'Enter' || event.key === ' ') {
                            event.preventDefault()
                            setSelectedNodeId(node.id)
                          }
                        }}
                        className="cursor-pointer"
                      >
                        <circle
                          cx={node.x}
                          cy={node.y}
                          r={isSelected ? 37 : 30}
                          fill="#D6AD55"
                          fillOpacity={isSelected ? 0.24 : 0.10}
                          stroke="#D6AD55"
                          strokeWidth={isSelected ? 3 : 1.6}
                          filter={isSelected ? 'url(#goldNodeGlow)' : undefined}
                        />

                        <circle
                          cx={node.x}
                          cy={node.y}
                          r="8"
                          fill="#F3D58A"
                        />

                        <text
                          x={node.x}
                          y={node.y + 50}
                          textAnchor="middle"
                          fill="#F3D58A"
                          fontSize="12"
                          fontWeight="700"
                        >
                          {truncate(node.label, 19)}
                        </text>

                        <text
                          x={node.x}
                          y={node.y + 66}
                          textAnchor="middle"
                          fill="#A89D89"
                          fontSize="10"
                        >
                          {truncate(node.type, 20)}
                        </text>
                      </g>
                    )
                  })}
                </svg>
              </div>

              <div className="mx-5 mb-5 flex flex-wrap gap-2 text-[10px] text-[#A89D89] md:mx-7">
                <span className="rounded-full border border-[#D6AD55]/20 px-3 py-2">
                  Click a node to inspect an entity
                </span>
                <span className="rounded-full border border-[#D6AD55]/20 px-3 py-2">
                  Lines show extracted relationships
                </span>
              </div>

              <div className="grid gap-3 border-t border-[#D6AD55]/15 p-5 sm:grid-cols-2 md:grid-cols-3 md:p-7">
                {positionedNodes.map((node) => (
                  <button
                    key={node.id}
                    onClick={() => setSelectedNodeId(node.id)}
                    className={`rounded-xl border p-4 text-left transition ${
                      activeNode?.id === node.id
                        ? 'border-[#D6AD55] bg-[#D6AD55]/15'
                        : 'border-[#D6AD55]/15 bg-black/20 hover:border-[#D6AD55]/50 hover:bg-[#D6AD55]/[0.06]'
                    }`}
                  >
                    <span className="block truncate text-sm font-semibold text-[#F3D58A]">
                      {node.label}
                    </span>
                    <span className="mt-1 block text-[10px] text-[#A89D89]">
                      {node.type}
                    </span>
                  </button>
                ))}
              </div>
            </>
          )}
        </section>

        {/* ENTITY DETAILS */}
        <aside className="space-y-5">

          <section className="overflow-hidden rounded-2xl border border-[#D6AD55]/25 bg-[#11100D]">

            <div className="border-b border-[#D6AD55]/15 p-5">
              <div className="flex items-center gap-2 text-[#F3D58A]">
                <Activity size={18} />
                <h3 className="text-sm font-bold">Entity Details</h3>
              </div>
              <p className="mt-1 text-[10px] text-[#928979]">
                Selected geological entity information
              </p>
            </div>

            {activeNode && !loading ? (
              <div className="p-5">

                {/* MINERAL IMAGE */}
                <div className="relative mb-5 flex h-[210px] items-center justify-center overflow-hidden rounded-xl border border-[#D6AD55]/20 bg-gradient-to-br from-[#292014] to-[#090909]">

                  {mineralImage ? (
                    <img
                      src={mineralImage}
                      alt={`${activeNode.label} geological specimen`}
                      className="h-full w-full object-cover"
                      onError={() => setMineralImage('')}
                    />
                  ) : (
                    <div className="flex flex-col items-center justify-center text-center">
                      {imageLoading ? (
                        <LoaderCircle size={30} className="animate-spin text-[#D6AD55]" />
                      ) : (
                        <svg viewBox="0 0 180 150" className="h-32 w-36">
                          <path d="M35 112 L47 53 L78 23 L111 42 L143 104 L118 128 L55 128 Z"
                            fill="#D6AD55" fillOpacity="0.35" stroke="#F3D58A" strokeWidth="2" />
                          <path d="M47 53 L78 23 L83 85 L55 128 Z"
                            fill="#F3D58A" fillOpacity="0.25" />
                          <path d="M78 23 L111 42 L83 85 Z"
                            fill="#E8C77D" fillOpacity="0.6" />
                          <path d="M83 85 L111 42 L143 104 L118 128 Z"
                            fill="#A77D32" fillOpacity="0.65" />
                          <path d="M55 128 L83 85 L118 128 Z"
                            fill="#D6AD55" fillOpacity="0.5" />
                        </svg>
                      )}

                      <p className="mt-2 text-[10px] tracking-wider text-[#B7AD9B]">
                        {imageLoading ? 'FINDING SPECIMEN IMAGE...' : 'SPECIMEN IMAGE UNAVAILABLE'}
                      </p>
                    </div>
                  )}

                  <div className="absolute bottom-3 left-3 rounded-full border border-[#D6AD55]/40 bg-black/75 px-3 py-1 text-[9px] font-semibold tracking-wider text-[#F3D58A]">
                    GEOLOGICAL SPECIMEN
                  </div>
                </div>

                <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-[#D6AD55]">
                  {activeNode.type}
                </p>

                <h3 className="mt-2 break-words text-2xl font-bold text-[#F3D58A]">
                  {activeNode.label}
                </h3>

                <div className="mt-4 rounded-xl border border-[#D6AD55]/15 bg-black/30 p-3">
                  <p className="text-[10px] uppercase tracking-wider text-[#928979]">
                    Entity Identifier
                  </p>
                  <p className="mt-1 break-all text-xs font-medium text-[#E4C77D]">
                    {activeNode.id}
                  </p>
                </div>

                {activeNode.description && (
                  <p className="mt-4 text-xs leading-6 text-[#B7AD9B]">
                    {activeNode.description}
                  </p>
                )}

                <div className="mt-5 border-t border-[#D6AD55]/15 pt-4">
                  <p className="text-[10px] font-bold uppercase tracking-[0.18em] text-[#D6AD55]">
                    Connected Relationships ({connectedRelationships.length})
                  </p>

                  {connectedRelationships.length ? (
                    <div className="mt-3 space-y-3">
                      {connectedRelationships.map((relationship) => (
                        <div
                          key={relationship.id}
                          className="rounded-xl border border-[#D6AD55]/15 bg-black/30 p-3"
                        >
                          <p className="break-words text-xs text-[#F4EBDD]">
                            {relationship.subject}
                          </p>
                          <p className="my-2 text-[10px] font-semibold uppercase tracking-wider text-[#D6AD55]">
                            {relationship.relation}
                          </p>
                          <p className="break-words text-xs text-[#F4EBDD]">
                            {relationship.object}
                          </p>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="mt-3 text-xs text-[#928979]">
                      No relationships are connected to this entity.
                    </p>
                  )}
                </div>
              </div>
            ) : (
              <div className="p-5 text-xs text-[#928979]">
                {loading ? 'Loading entity information...' : 'Select a graph node to inspect its details.'}
              </div>
            )}
          </section>

          {/* SOURCE DOCUMENT */}
          <section className="rounded-2xl border border-[#D6AD55]/20 bg-[#11100D] p-5">
            <p className="text-[10px] font-bold tracking-[0.2em] text-[#D6AD55]">
              SOURCE DOCUMENT
            </p>

            <p className="mt-3 break-all text-sm font-semibold text-[#F4EBDD]">
              {loading ? 'Loading...' : documentName}
            </p>

            {analysis?.report_id && (
              <p className="mt-2 break-all text-[10px] text-[#928979]">
                Report ID: {analysis.report_id}
              </p>
            )}

            <div className="mt-5 space-y-3 border-t border-[#D6AD55]/15 pt-4 text-xs">
              <div className="flex justify-between">
                <span className="text-[#928979]">Graph nodes</span>
                <span className="font-semibold text-[#F3D58A]">{graphNodes.length}</span>
              </div>

              <div className="flex justify-between">
                <span className="text-[#928979]">Relationships</span>
                <span className="font-semibold text-[#F3D58A]">{graphRelationships.length}</span>
              </div>
            </div>

            <button
              onClick={fetchLatestAnalysis}
              disabled={loading}
              className="mt-5 flex w-full items-center justify-center gap-2 rounded-xl border border-[#D6AD55]/40 bg-[#D6AD55]/10 px-4 py-3 text-xs font-bold text-[#F3D58A] transition hover:bg-[#D6AD55]/20 disabled:opacity-50"
            >
              {loading && <LoaderCircle size={14} className="animate-spin" />}
              {loading ? 'Refreshing...' : 'Refresh Graph Data'}
            </button>
          </section>
        </aside>
      </div>

      {graphRelationships.length > 0 && (
        <p className="text-[10px] leading-5 text-[#827866]">
          Relationships are candidate connections extracted from the source
          document. They should not be treated as independently verified
          geological conclusions.
        </p>
      )}
    </div>
  )
}


/* ---------------- USER MANAGEMENT ---------------- */

function UserManagement({ currentUser }) {
  const [users, setUsers] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [search, setSearch] = useState('')
  const [updatingId, setUpdatingId] = useState(null)

  const fetchUsers = async () => {
    const token = getToken()
    if (!token) { setError('Your session has expired. Please sign in again.'); setLoading(false); return }
    setLoading(true)
    setError('')
    try {
      const response = await fetch(`${API_BASE_URL}/auth/users`, { method: 'GET', headers: { Authorization: `Bearer ${token}` } })
      const data = await readResponse(response)
      if (!response.ok) throw new Error(data.detail || 'Unable to retrieve user accounts.')
      setUsers(Array.isArray(data) ? data : [])
    } catch (err) {
      setError(err.message || 'Unable to connect to the user management service.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { void Promise.resolve().then(() => fetchUsers()) }, [])

  const updateUser = async (targetUser, updates) => {
    const token = getToken()
    if (!token) { setError('Your session has expired. Please sign in again.'); return }
    setUpdatingId(targetUser.id)
    setError('')
    setNotice('')
    try {
      let endpoint = ''
      let payload = {}
      if (Object.prototype.hasOwnProperty.call(updates, 'role')) {
        endpoint = `/auth/users/${targetUser.id}/role`
        payload = { role: updates.role }
      } else if (Object.prototype.hasOwnProperty.call(updates, 'is_active')) {
        endpoint = `/auth/users/${targetUser.id}/status`
        payload = { is_active: updates.is_active }
      } else { return }

      const response = await fetch(`${API_BASE_URL}${endpoint}`, {
        method: 'PATCH',
        headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })
      const data = await readResponse(response)
      if (!response.ok) throw new Error(data.detail || 'Unable to update this user.')
      setNotice(Object.prototype.hasOwnProperty.call(updates, 'role') ? `Role updated successfully for ${targetUser.full_name}.` : `Account status updated successfully for ${targetUser.full_name}.`)
      await fetchUsers()
    } catch (err) {
      setError(err.message || 'The user update could not be completed.')
    } finally {
      setUpdatingId(null)
    }
  }

  const handleRoleChange = (targetUser, newRole) => {
    if (newRole === targetUser.role) return
    if (String(targetUser.id) === String(currentUser?.id)) { setError('You cannot change your own administrator role here.'); return }
    if (!window.confirm(`Change ${targetUser.full_name}'s role to ${newRole}?`)) return
    updateUser(targetUser, { role: newRole })
  }

  const handleStatusChange = (targetUser) => {
    if (String(targetUser.id) === String(currentUser?.id)) { setError('You cannot deactivate your own account.'); return }
    const nextStatus = !targetUser.is_active
    const action = nextStatus ? 'activate' : 'deactivate'
    if (!window.confirm(`Are you sure you want to ${action} ${targetUser.full_name}'s account?`)) return
    updateUser(targetUser, { is_active: nextStatus })
  }

  const normalizedSearch = search.trim().toLowerCase()
  const filteredUsers = users.filter((userItem) => [userItem.full_name, userItem.email, userItem.role, userItem.id].join(' ').toLowerCase().includes(normalizedSearch))
  const activeCount = users.filter((item) => item.is_active).length
  const adminCount = users.filter((item) => item.role === 'administrator').length
  const verifiedCount = users.filter((item) => item.is_verified).length
  const initials = (name) => String(name || 'User').trim().split(/\s+/).slice(0, 2).map((part) => part[0]).join('').toUpperCase()

  return (
    <div className="geo-page geo-premium-page mx-auto max-w-7xl space-y-7">
      <section className="geo-premium-hero geo-users-hero geo-illustrated-hero geo-users-art">
        <div className="geo-premium-hero-art" aria-hidden="true"><img src="/geo-mountain-sunrise.svg" alt="" /></div>
        <div className="geo-premium-eyebrow"><ShieldCheck size={14} /> SECURE ADMINISTRATION</div>
        <div className="geo-premium-hero-copy">
          <h2>User <span>Management</span></h2>
          <p>Manage the people behind your geological intelligence workspace. Review account status, verification and platform permissions.</p>
        </div>
        <div className="geo-premium-hero-foot"><span>GEO NEXUS AI</span><i /> <span>ACCESS CONTROL CENTER</span></div>
      </section>

      <div className="geo-users-summary">
        {[{ label: 'Total users', value: users.length, icon: Users }, { label: 'Active accounts', value: activeCount, icon: CheckCircle2 }, { label: 'Administrators', value: adminCount, icon: ShieldCheck }, { label: 'Verified accounts', value: verifiedCount, icon: Fingerprint }].map((item, index) => {
          const Icon = item.icon
          return <article className="geo-premium-stat" key={item.label}><span className={`geo-premium-stat-icon ${index === 1 ? 'is-success' : ''}`}><Icon size={19} /></span><div><p>{item.label}</p><strong>{loading ? 'Ã¢â‚¬â€' : item.value}</strong><small>{['Registered platform profiles', 'Accounts with access enabled', 'Privileged workspace roles', 'Email verification completed'][index]}</small></div></article>
        })}
      </div>

      {notice && <div role="status" className="geo-premium-notice"><CheckCircle2 size={18} /><span>{notice}</span></div>}
      {error && <div role="alert" className="geo-premium-alert"><AlertCircle size={18} /><span>{error}</span></div>}

      <section className="geo-premium-section">
        <div className="geo-premium-section-heading geo-users-heading">
          <div><span className="geo-premium-section-kicker">WORKSPACE DIRECTORY</span><h3>Registered platform users</h3><p>Review user identity and manage their access permissions.</p></div>
          <button onClick={() => { setNotice(''); fetchUsers() }} disabled={loading} className="geo-premium-refresh">{loading ? <LoaderCircle size={15} className="animate-spin" /> : <RefreshCw size={15} />}{loading ? 'Loading...' : 'Refresh users'}</button>
        </div>

        <div className="geo-users-search"><Users size={17} /><input type="text" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search name, email, role or user ID..." aria-label="Search users" /><span>{filteredUsers.length} {filteredUsers.length === 1 ? 'result' : 'results'}</span></div>

        {loading && <div className="geo-premium-empty"><LoaderCircle size={24} className="animate-spin" /><p>Loading registered users...</p></div>}
        {!loading && users.length === 0 && !error && <div className="geo-premium-empty"><Users size={29} /><h4>No user accounts found</h4><p>Registered accounts will appear here.</p></div>}
        {!loading && users.length > 0 && filteredUsers.length === 0 && <div className="geo-premium-empty"><FileSearch size={25} /><h4>No matching users</h4><p>Try another name, email address or role.</p></div>}

        {!loading && filteredUsers.length > 0 && (
          <div className="geo-user-list">
            {filteredUsers.map((userItem) => {
              const isSelf = String(userItem.id) === String(currentUser?.id)
              const isUpdating = updatingId === userItem.id
              return (
                <article key={userItem.id} className="geo-user-card">
                  <div className="geo-user-identity">
                    <div className="geo-user-avatar">{initials(userItem.full_name)}</div>
                    <div className="geo-user-name-wrap">
                      <div className="geo-user-name-line"><h4>{userItem.full_name || 'Unnamed User'}</h4>{isSelf && <span className="geo-user-you">YOU</span>}</div>
                      <p><Mail size={13} />{userItem.email}</p>
                      <small>USER ID Ã‚Â· {userItem.id}</small>
                    </div>
                  </div>
                  <div className="geo-user-badges">
                    <span className={`geo-user-status ${userItem.is_active ? 'active' : 'inactive'}`}><i />{userItem.is_active ? 'Active' : 'Inactive'}</span>
                    <span className={`geo-user-verified ${userItem.is_verified ? 'verified' : 'unverified'}`}><Fingerprint size={12} />{userItem.is_verified ? 'Verified' : 'Not verified'}</span>
                  </div>
                  <div className="geo-user-controls">
                    <label><span>Assigned role</span><select value={userItem.role || 'researcher'} disabled={isUpdating || isSelf} onChange={(event) => handleRoleChange(userItem, event.target.value)}><option value="researcher">Researcher</option><option value="geologist">Geologist</option><option value="administrator">Administrator</option></select></label>
                    <label><span>Account access</span><button onClick={() => handleStatusChange(userItem)} disabled={isUpdating || isSelf} className={`geo-user-access ${userItem.is_active ? 'deactivate' : 'activate'}`}>{isUpdating ? <LoaderCircle size={14} className="animate-spin" /> : userItem.is_active ? <LockKeyhole size={14} /> : <CheckCircle2 size={14} />}{isUpdating ? 'Updating...' : userItem.is_active ? 'Deactivate' : 'Activate'}</button></label>
                  </div>
                  {isSelf && <p className="geo-user-self-note">Your own administrator role and account status are protected on this screen.</p>}
                </article>
              )
            })}
          </div>
        )}
      </section>
    </div>
  )
}

export default App
