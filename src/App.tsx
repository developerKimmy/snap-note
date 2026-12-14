import { Route, Routes } from 'react-router'
import Layout from './components/Layout.tsx'
import CardsPage from './pages/CardsPage.tsx'
import HomePage from './pages/HomePage.tsx'
import ImportPage from './pages/ImportPage.tsx'
import NotFoundPage from './pages/NotFoundPage.tsx'
import SettingsPage from './pages/SettingsPage.tsx'
import StudyPage from './pages/StudyPage.tsx'

// 주소(path)마다 어떤 화면을 보여 줄지 정한다.
function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<HomePage />} />
        <Route path="cards" element={<CardsPage />} />
        <Route path="study" element={<StudyPage />} />
        <Route path="import" element={<ImportPage />} />
        <Route path="settings" element={<SettingsPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  )
}

export default App
