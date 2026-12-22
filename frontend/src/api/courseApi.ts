import type { AxiosResponse } from "axios";
import client from "./client";
import { getBatches as getAllBatches } from "../services/batches";
import type { Batch } from "../types/batch";
export type { Batch } from "../types/batch";

export interface Course {
  id: number;
  title: string;
}

interface Paginated<T> {
  results: T[];
  next: string | null;
}

export async function getCourses(): Promise<Course[]> {
  const courses: Course[] = [];
  let url: string | null = "/courses/";
  while (url) {
    const response: AxiosResponse<Paginated<Course> | Course[]> =
      await client.get<Paginated<Course> | Course[]>(url);
    if (Array.isArray(response.data)) {
      courses.push(...response.data);
      break;
    }
    courses.push(...response.data.results);
    if (!response.data.next) {
      url = null;
    } else {
      const nextUrl: URL = new URL(response.data.next, window.location.origin);
      const apiPath = client.defaults.baseURL
        ? new URL(client.defaults.baseURL, window.location.origin).pathname.replace(/\/$/, "")
        : "";
      const endpointPath: string = apiPath && nextUrl.pathname.startsWith(`${apiPath}/`)
        ? nextUrl.pathname.slice(apiPath.length)
        : nextUrl.pathname;
      url = `${endpointPath}${nextUrl.search}`;
    }
  }
  return courses;
}

export async function getBatches(): Promise<Batch[]> {
  return getAllBatches();
}
