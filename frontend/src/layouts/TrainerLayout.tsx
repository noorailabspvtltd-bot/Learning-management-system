import { trainerMenu } from "./menus";
import PortalLayout from "./PortalLayout";

export default function TrainerLayout() {
  return <PortalLayout portalName="Trainer" menu={trainerMenu} />;
}
