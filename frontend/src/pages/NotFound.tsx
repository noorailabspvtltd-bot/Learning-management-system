import { Link } from "react-router-dom";

export default function NotFound() {
  return (
    <main className="grid min-h-screen place-items-center bg-[#f8faff] p-8 text-center text-[#1d2037]">
      <div>
        <p className="text-sm font-semibold text-[#4434a6]">404</p>
        <h1 className="mt-2 text-3xl font-bold">Page not found</h1>
        <p className="mt-2 text-[#596174]">The page you are looking for does not exist.</p>
        <Link to="/" className="mt-6 inline-block font-semibold text-[#315fd1] hover:underline">
          Go to my portal
        </Link>
      </div>
    </main>
  );
}
