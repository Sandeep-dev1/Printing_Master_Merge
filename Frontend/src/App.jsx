import { BrowserRouter as Router, Route, Routes } from "react-router-dom";
import Login from "./component/Login"
import Home from "./component/Home"
import Pcs from "./component/Pcs";
import Novex from "./component/Novex";



// styles
import "./Styles/Utils.css"
import "./Styles/Home.css"
import "./Styles/Pcs.css"
import "./Styles/App.css"


function App() {
  return (
    <Router>
      <Routes>
        <Route path="/" element={<Login />} />
        <Route path="/Home" element={<Home />} />
        <Route path="/Pcs" element={<Pcs />} />
        <Route path="/Novex" element={<Novex />} />
      </Routes>
    </Router>
  )
}

export default App

export const Server = 'http://43.242.225.200:6009';
export const FileGeneration = 'http://43.242.225.200:6018';
export const LogInsert = 'http://43.242.225.200:6003';

// export const Server = 'http://localhost:8000';
// export const FileGeneration = 'http://localhost:5018';
// export const LogInsert = 'http://localhost:5003';

