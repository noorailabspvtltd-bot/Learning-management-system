import { studentMenu } from "./menus";
import PortalLayout from "./PortalLayout";

export default function StudentLayout() {
  return <PortalLayout portalName="Student" menu={studentMenu} />;
}
