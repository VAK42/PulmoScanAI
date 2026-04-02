import React from "react";
import { Activity, Zap, Sparkles, Crown } from "lucide-react";
export interface PlanTheme {
  icon: React.ReactNode;
  color: string;
  bg: string;
  btn: string;
  line: string;
  isPopular: boolean;
}
export const getPlanTheme = (sortOrder: number): PlanTheme => {
  if (sortOrder === 1) return {
    icon: <Zap className="w-7 h-7" />,
    color: "border-teal-500 dark:border-teal-500",
    bg: "bg-teal-50/50 dark:bg-teal-900/10",
    btn: "bg-teal-600 hover:bg-teal-700 text-white",
    line: "text-teal-500",
    isPopular: true
  }
  if (sortOrder === 2) return {
    icon: <Sparkles className="w-7 h-7" />,
    color: "border-indigo-500 dark:border-indigo-500",
    bg: "bg-indigo-50/50 dark:bg-indigo-900/10",
    btn: "bg-indigo-600 hover:bg-indigo-700 text-white",
    line: "text-indigo-500",
    isPopular: false
  }
  if (sortOrder >= 3) return {
    icon: <Crown className="w-7 h-7" />,
    color: "border-amber-500 dark:border-amber-500",
    bg: "bg-amber-50/50 dark:bg-amber-900/10",
    btn: "bg-amber-600 hover:bg-amber-700 text-white",
    line: "text-amber-500",
    isPopular: false
  }
  return {
    icon: <Activity className="w-7 h-7" />,
    color: "border-slate-300 dark:border-slate-700",
    bg: "",
    btn: "bg-slate-200 dark:bg-slate-800 text-slate-900 dark:text-white hover:bg-slate-300 dark:hover:bg-slate-700",
    line: "text-slate-400",
    isPopular: false
  }
}