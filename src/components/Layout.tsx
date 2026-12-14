import { Link, NavLink, Outlet } from 'react-router'

const menu = [
  { to: '/', label: '홈' },
  { to: '/cards', label: '카드' },
  { to: '/import', label: '가져오기' },
  { to: '/settings', label: '설정' },
]

// 모든 화면에 공통으로 보이는 틀. <Outlet /> 자리에 각 화면이 들어간다.
function Layout() {
  return (
    <>
      <header className="header">
        <Link to="/" className="logo">
          snap-note
        </Link>
        <nav className="nav" aria-label="주 메뉴">
          {menu.map(({ to, label }) => (
            <NavLink key={to} to={to} end={to === '/'}>
              {label}
            </NavLink>
          ))}
        </nav>
      </header>
      <main className="main">
        <Outlet />
      </main>
    </>
  )
}

export default Layout
