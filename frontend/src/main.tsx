import { createRoot } from 'react-dom/client';
import './style.css';
function App() { return <main><h1>FinTrack</h1><p>Personal finance, made simpler.</p><p>Application foundation — features in development.</p></main>; }
createRoot(document.getElementById('root')!).render(<App />);
