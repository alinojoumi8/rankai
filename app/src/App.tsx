import { HashRouter, Routes, Route } from 'react-router-dom'
import Layout from './components/Layout'
import Home from './pages/Home'
import Analyzer from './pages/Analyzer'
import Content from './pages/Content'
import Backlinks from './pages/Backlinks'
import About from './pages/About'
import Pricing from './pages/Pricing'

export default function App() {
  return (
    <HashRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route path="/" element={<Home />} />
          <Route path="/analyzer" element={<Analyzer />} />
          <Route path="/content" element={<Content />} />
          <Route path="/backlinks" element={<Backlinks />} />
          <Route path="/about" element={<About />} />
          <Route path="/pricing" element={<Pricing />} />
        </Route>
      </Routes>
    </HashRouter>
  )
}
