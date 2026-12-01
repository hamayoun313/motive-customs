import { BrowserRouter, Route, Routes } from 'react-router-dom'
import AdminLayout from './admin/AdminLayout'
import { AdminAuthProvider } from './admin/AuthContext'
import AdminDashboard from './admin/pages/Dashboard'
import AdminLeads from './admin/pages/Leads'
import AdminLogin from './admin/pages/Login'
import AdminProductEdit from './admin/pages/ProductEdit'
import AdminProducts from './admin/pages/Products'
import AdminSettings from './admin/pages/Settings'
import Layout from './components/Layout'
import About from './pages/About'
import Contact from './pages/Contact'
import Customise from './pages/Customise'
import Home from './pages/Home'
import ProductDetail from './pages/ProductDetail'
import Quote from './pages/Quote'
import Services from './pages/Services'
import Shop from './pages/Shop'
import { ThemeProvider } from './theme/ThemeProvider'

export default function App() {
  return (
    <ThemeProvider>
      <BrowserRouter>
        <Routes>
          <Route
            path="/manage/login"
            element={(
              <AdminAuthProvider>
                <AdminLogin />
              </AdminAuthProvider>
            )}
          />
          <Route
            path="/manage"
            element={(
              <AdminAuthProvider>
                <AdminLayout />
              </AdminAuthProvider>
            )}
          >
            <Route index element={<AdminDashboard />} />
            <Route path="products" element={<AdminProducts />} />
            <Route path="products/:slug" element={<AdminProductEdit />} />
            <Route path="leads" element={<AdminLeads />} />
            <Route path="settings" element={<AdminSettings />} />
          </Route>

          <Route element={<Layout />}>
            <Route index element={<Home />} />
            <Route path="services" element={<Services />} />
            <Route path="shop" element={<Shop />} />
            <Route path="shop/:slug" element={<ProductDetail />} />
            <Route path="customise" element={<Customise />} />
            <Route path="about" element={<About />} />
            <Route path="contact" element={<Contact />} />
            <Route path="quote" element={<Quote />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </ThemeProvider>
  )
}
