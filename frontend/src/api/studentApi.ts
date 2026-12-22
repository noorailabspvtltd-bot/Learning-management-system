import client from "./client";
import type { Student, Paginated } from "../types/student";

export const getStudents = (page = 1, search = "") =>
  client.get<Paginated<Student>>("/students/", { params: { page, search } });

export const getStudent = (id: string) => client.get<Student>(`/students/${id}/`);

export const createStudent = (data: Student) => client.post("/students/", data);

export const updateStudent = (id: string, data: Student) =>
  client.put(`/students/${id}/`, data);

export const deleteStudent = (id: number) => client.delete(`/students/${id}/`);