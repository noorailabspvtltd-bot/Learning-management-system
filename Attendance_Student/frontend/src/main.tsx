import React from "react";
import ReactDOM from "react-dom/client";
import AttendancePage from "./features/attendance/AttendancePage";
import "./styles.css";

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <AttendancePage />
  </React.StrictMode>,
);
