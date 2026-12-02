if (import.meta.env.DEV) {
}

import {createRoot} from 'react-dom/client';
import App from './App';
import './style.css';
const root=document.getElementById('root');if(!root)throw Error('Missing application root');createRoot(root).render(<App/>);
