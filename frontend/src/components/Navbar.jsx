import { useState } from 'react'
import { Link, NavLink } from 'react-router-dom'

export default function Navbar() {
  const [open, setOpen] = useState(false)

  return (
    <nav className="navbar">
      <div className="navbar__inner">
        <Link to="/" className="navbar__logo" onClick={() => setOpen(false)}>
          <div>
            <span>Blu</span><span className="navbar__logo-accent">Oria</span>
            <span className="navbar__logo-sub">Fashion Intelligence</span>
          </div>
        </Link>

        <ul className="navbar__links">
          <li><NavLink to="/">Home</NavLink></li>
          <li><NavLink to="/search">Search</NavLink></li>
          <li><NavLink to="/browse">Browse</NavLink></li>
        </ul>

        <button
          className="navbar__hamburger"
          aria-label="Toggle menu"
          onClick={() => setOpen(o => !o)}
        >
          <span style={open ? { transform: 'rotate(45deg) translate(5px, 5px)' } : {}} />
          <span style={open ? { opacity: 0 } : {}} />
          <span style={open ? { transform: 'rotate(-45deg) translate(5px, -5px)' } : {}} />
        </button>
      </div>

      <div className={`navbar__mobile ${open ? 'open' : ''}`}>
        <NavLink to="/"      onClick={() => setOpen(false)}>Home</NavLink>
        <NavLink to="/search" onClick={() => setOpen(false)}>Search</NavLink>
        <NavLink to="/browse" onClick={() => setOpen(false)}>Browse</NavLink>
      </div>
    </nav>
  )
}
