import { BrowserRouter, useRoutes } from "react-router-dom";
import { AuthProvider } from "./auth/AuthContext";
import HomeRedirect from "./pages/HomeRedirect";
import NotFound from "./pages/NotFound";
import { adminRoutes } from "./routes/adminRoutes";
import { studentRoutes } from "./routes/studentRoutes";
import { trainerRoutes } from "./routes/trainerRoutes";

// App only combines the portal routes. Each portal owns its own route file.
function AppRoutes() {
  return useRoutes([
    { path: "/", element: <HomeRedirect /> },
    adminRoutes,
    trainerRoutes,
    studentRoutes,
    { path: "*", element: <NotFound /> },
  ]);
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </AuthProvider>
  );
}
