/** The login worked, but the user is not in the ADMIN, TRAINER or STUDENT group, so no portal fits. */
export class NoRoleError extends Error {
  constructor() {
    super("Your account has no role yet. Please contact your administrator.");
    this.name = "NoRoleError";
  }
}
