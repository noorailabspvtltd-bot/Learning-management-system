import { useEffect, useState } from "react";
import CourseManagement from "./modules/course-management/CourseManagement";

function App() {
  const [path, setPath] = useState(window.location.pathname);

  useEffect(() => {
    const handleNavigation = () => {
      setPath(window.location.pathname);
    };

    window.addEventListener("popstate", handleNavigation);

    return () => {
      window.removeEventListener("popstate", handleNavigation);
    };
  }, []);

  if (path === "/") {
    window.history.replaceState({}, "", "/courses");
    return <CourseManagement />;
  }

  if (path === "/courses") {
    return <CourseManagement />;
  }

  return (
    <main>
      <h2>Page not found</h2>
      <a href="/courses">Go to Course Management</a>
    </main>
  );
}

export default App;