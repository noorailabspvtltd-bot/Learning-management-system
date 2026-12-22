import { adminMenu } from "./menus";
import PortalLayout from "./PortalLayout";

export default function AdminLayout() {
  return <PortalLayout portalName="Admin" menu={adminMenu} />;
}
