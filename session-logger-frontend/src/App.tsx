import { Navigate, Routes, Route } from "react-router";

// CSS
import "./App.css";

// Components/Pages
import Header from "./components/Header";
import LogNewSession from "./pages/LogNewSession";
import NoMatchingRoute from "./pages/NoMatchingRoute";

function App() {
  return (
    <>
      <Header>Session Logger</Header>
      <Routes>
        <Route path="/" element={<Navigate to="/log-new-session" replace />} />
        <Route path="/log-new-session" element={<LogNewSession />} />
        <Route path="*" element={<NoMatchingRoute />} />
      </Routes>
    </>
  );
}

export default App;
