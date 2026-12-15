import { NotificationsView } from "@/features/exchange/NotificationsView";

export const metadata = {
  title: "Account Notifications — V-SURAKSHA",
};

export default function AccountNotificationsPage() {
  return (
    <div className="vs-page">
      <NotificationsView />
    </div>
  );
}
