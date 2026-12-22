import { beforeEach, describe, expect, it, vi } from "vitest";

const get = vi.hoisted(() => vi.fn());
vi.mock("../../../api/client", () => ({ default: { get } }));

import { ApiError, attendanceApi } from "./api";

// Shaped like an axios error (axios.isAxiosError only checks the isAxiosError flag).
function axiosError(status: number, data: unknown) {
  return { isAxiosError: true, message: "Request failed", response: { status, data } };
}

describe("student attendance api", () => {
  beforeEach(() => {
    get.mockReset();
  });

  it("uses the shared client and the new profile URL", async () => {
    get.mockResolvedValue({ data: { name: "Sam", student_number: "S-1" } });
    await expect(attendanceApi.me()).resolves.toEqual({ name: "Sam", student_number: "S-1" });
    expect(get).toHaveBeenCalledWith("/attendance/profile/");
  });

  it("turns an HTTP error into an ApiError with the status and detail", async () => {
    get.mockImplementation(() => Promise.reject(axiosError(403, { detail: "Students only." })));
    let error: unknown;
    try {
      await attendanceApi.summary();
    } catch (caught) {
      error = caught;
    }
    expect(error).toBeInstanceOf(ApiError);
    expect((error as ApiError).status).toBe(403);
    expect((error as ApiError).message).toBe("Students only.");
  });

  it("downloads the export from the student export URL", async () => {
    get.mockResolvedValue({ data: new Blob(["a,b"]) });
    URL.createObjectURL = vi.fn(() => "blob:report");
    URL.revokeObjectURL = vi.fn();
    const click = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});

    await attendanceApi.export("csv", 2026, 12);

    expect(get).toHaveBeenCalledWith("/attendance/student-export/?format=csv&year=2026&month=12", {
      responseType: "blob",
    });
    expect(click).toHaveBeenCalled();
  });
});
