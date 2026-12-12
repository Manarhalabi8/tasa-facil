import { Navigate, Route, Routes } from 'react-router-dom';

import Layout from './components/Layout.jsx';
import ProtectedRoute from './components/ProtectedRoute.jsx';
import Dashboard from './pages/Dashboard.jsx';
import Login from './pages/Login.jsx';
import Productos from './pages/Productos.jsx';
import Presupuestos from './pages/Presupuestos.jsx';
import Register from './pages/Register.jsx';
import Tasas from './pages/Tasas.jsx';

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/registro" element={<Register />} />

      <Route element={<ProtectedRoute />}>
        <Route element={<Layout />}>
          <Route index element={<Dashboard />} />
          <Route path="tasas" element={<Tasas />} />
          <Route path="productos" element={<Productos />} />
          <Route path="presupuestos" element={<Presupuestos />} />
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
