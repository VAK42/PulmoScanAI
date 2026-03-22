export const formatDate = (isoString: string): string => {
  return new Date(isoString).toLocaleDateString("vi-VN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit"
  });
};
export const formatRiskScore = (score: number): string => {
  return `${(score * 100).toFixed(1)}%`;
};
export const getRiskBgColor = (riskLabel: string | null): string => {
  switch (riskLabel) {
    case "malignant":
      return "bg-red-500/20 text-red-400 border-red-500/30";
    case "benign":
      return "bg-emerald-500/20 text-emerald-400 border-emerald-500/30";
    default:
      return "bg-gray-500/20 text-gray-400 border-gray-500/30";
  }
};