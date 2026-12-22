import { Navigate, Routes, Route } from "react-router";

// CSS
import "./App.css";

// Components/Pages
import { HOME_PATH, LOG_SESSION_PATH, LOGIN_PATH } from "./config/paths";
import Header from "./components/Header";
import LogNewSession from "./pages/LogNewSession";
import Login from "./pages/Login";
import NoMatchingRoute from "./pages/NoMatchingRoute";

function App() {
  return (
    <>
      <Header>Session Logger</Header>
      <Routes>
        <Route path={HOME_PATH} element={<Navigate to={LOG_SESSION_PATH} replace />} />
        <Route path={LOGIN_PATH} element={<Login />} />
        <Route path={LOG_SESSION_PATH} element={<LogNewSession />} />
        <Route path="*" element={<NoMatchingRoute />} />
      </Routes>
    </>
  );
}

export default App;
