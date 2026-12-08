import { BrowserRouter, Navigate, Route, Routes, useLocation, useParams } from 'react-router-dom'
import AdminLayout from './admin/AdminLayout'
import { AdminAuthProvider } from './admin/AuthContext'
import AdminContent from './admin/pages/Content'
import AdminDashboard from './admin/pages/Dashboard'
import AdminLeads from './admin/pages/Leads'
import AdminLogin from './admin/pages/Login'
import AdminOrderDetail from './admin/pages/OrderDetail'
import AdminOrders from './admin/pages/Orders'
import AdminProductEdit from './admin/pages/ProductEdit'
import AdminProducts from './admin/pages/Products'
import AdminSettings from './admin/pages/Settings'
import { CartProvider } from './cart/CartContext'
import CheckoutLayout from './components/CheckoutLayout'
import Layout from './components/Layout'
import { ContentProvider } from './content/ContentContext'
import About from './pages/About'
import Contact from './pages/Contact'
import Customise from './pages/Customise'
import Home from './pages/Home'
import ProductDetail from './pages/ProductDetail'
import Cart from './pages/Cart'
import Checkout from './pages/Checkout'
import CheckoutComplete from './pages/CheckoutComplete'
import Quote from './pages/Quote'
import Services from './pages/Services'
import Shop from './pages/Shop'
import { ThemeProvider } from './theme/ThemeProvider'

/** Keep old /manage bookmarks working after the /admin rename. */
function LegacyManageRedirect() {
  const { '*': rest } = useParams()
  const { search } = useLocation()
  const suffix = rest ? `/${rest}` : ''
  return <Navigate to={`/admin${suffix}${search}`} replace />
}

export default function App() {
  return (
    <ThemeProvider>
      <ContentProvider>
        <CartProvider>
        <BrowserRouter>
          <Routes>
            <Route
              path="/admin/login"
              element={(
                <AdminAuthProvider>
                  <AdminLogin />
                </AdminAuthProvider>
              )}
            />
            <Route
              path="/admin"
              element={(
                <AdminAuthProvider>
                  <AdminLayout />
                </AdminAuthProvider>
              )}
            >
              <Route index element={<AdminDashboard />} />
              <Route path="products" element={<AdminProducts />} />
              <Route path="products/:slug" element={<AdminProductEdit />} />
              <Route path="orders" element={<AdminOrders />} />
              <Route path="orders/:id" element={<AdminOrderDetail />} />
              <Route path="leads" element={<AdminLeads />} />
              <Route path="content" element={<AdminContent />} />
              <Route path="settings" element={<AdminSettings />} />
              <Route path="*" element={<Navigate to="/admin" replace />} />
            </Route>

            {/* Legacy aliases — /manage/* → /admin/* */}
            <Route path="/manage/*" element={<LegacyManageRedirect />} />

            <Route element={<CheckoutLayout />}>
              <Route path="checkout" element={<Checkout />} />
              <Route path="checkout/complete" element={<CheckoutComplete />} />
            </Route>

            <Route element={<Layout />}>
              <Route index element={<Home />} />
              <Route path="services" element={<Services />} />
              <Route path="shop" element={<Shop />} />
              <Route path="shop/:slug" element={<ProductDetail />} />
              <Route path="cart" element={<Cart />} />
              <Route path="customise" element={<Customise />} />
              <Route path="about" element={<About />} />
              <Route path="contact" element={<Contact />} />
              <Route path="quote" element={<Quote />} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Route>
          </Routes>
        </BrowserRouter>
        </CartProvider>
      </ContentProvider>
    </ThemeProvider>
  )
}
