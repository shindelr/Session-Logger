import { Navigate, Routes, Route } from "react-router";

// CSS
import "./App.css";

// Components/Pages
import { LOGIN_PATH } from "./config/paths";
import Header from "./components/Header";
import LogNewSession from "./pages/LogNewSession";
import Login from "./pages/Login";
import NoMatchingRoute from "./pages/NoMatchingRoute";

function App() {
  return (
    <>
      <Header>Session Logger</Header>
      <Routes>
        <Route path="/" element={<Navigate to="/log-new-session" replace />} />
        <Route path={LOGIN_PATH} element={<Login />} />
        <Route path="/log-new-session" element={<LogNewSession />} />
        <Route path="*" element={<NoMatchingRoute />} />
      </Routes>
    </>
  );
}

export default App;
