import { SolutionDetailView } from "@/features/exchange/SolutionDetailView";

export const metadata = {
  title: "Solution Details — V-SURAKSHA",
};

export default async function SolutionDetailPage({ params }) {
  const { ref } = await params;
  return <SolutionDetailView solutionRef={ref} />;
}
