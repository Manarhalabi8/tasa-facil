import { NavLink, Outlet, useNavigate } from 'react-router-dom';

import { useAuth } from '../context/AuthContext.jsx';

export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  async function handleLogout() {
    await logout();
    navigate('/login', { replace: true });
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          TasaFácil <span>API</span>
        </div>

        <nav className="nav">
          <NavLink to="/" end>
            Panel
          </NavLink>
          <NavLink to="/tasas">Tasas</NavLink>
          <NavLink to="/productos">Productos</NavLink>
          <NavLink to="/presupuestos">Presupuestos</NavLink>
        </nav>

        <div className="user-box">
          <span className="user-email">{user?.email}</span>
          <button className="btn btn-ghost" onClick={handleLogout}>
            Salir
          </button>
        </div>
      </header>

      <main className="content">
        <Outlet />
      </main>

      <footer className="footer">
        TasaFácil · Django REST Framework + Vite.js
      </footer>
    </div>
  );
}
