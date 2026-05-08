import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { LanguageProvider } from './context/LanguageContext';
import Navbar from './components/Navbar';
import Home from './pages/Home';
import Bosses from './pages/Bosses';
import Players from './pages/Players';
import Catacombs from './pages/Catacombs';
import Login from './pages/Login';
import Factions from './pages/Factions';
import Dashboard from './pages/Dashboard';
import Footer from './components/Footer';
import CookieBanner from './components/CookieBanner';
import MetrikaTracker from './components/MetrikaTracker';

export default function App() {
  return (
    <LanguageProvider>
      <AuthProvider>
        <BrowserRouter>
          <MetrikaTracker />
          <Navbar />
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/bosses" element={<Bosses />} />
            <Route path="/players" element={<Players />} />
            <Route path="/catacombs" element={<Catacombs />} />
            <Route path="/factions" element={<Factions />} />
            <Route path="/login" element={<Login />} />
            <Route path="/dashboard" element={<Dashboard />} />
          </Routes>
          <Footer />
        </BrowserRouter>
        <CookieBanner />
      </AuthProvider>
    </LanguageProvider>
  );
}
