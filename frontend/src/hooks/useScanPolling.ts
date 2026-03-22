"use client";
import { useState, useEffect, useCallback } from "react";
import { getScanStatus } from "@/services/scanService";
export const useScanPolling = (scanId: string | null) => {
  const [currentStatus, setCurrentStatus] = useState<string>("pending");
  const [isPolling, setIsPolling] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const poll = useCallback(async () => {
    if (!scanId) return;
    try {
      const data = await getScanStatus(scanId);
      setCurrentStatus(data.status);
      setErrorMessage(data.errorMessage || null);
      if (data.status === "done" || data.status === "failed") {
        setIsPolling(false);
      }
    } catch {
      setErrorMessage("Failed To Fetch Status!");
    }
  }, [scanId]);
  useEffect(() => {
    if (!scanId) return;
    setIsPolling(true);
    setCurrentStatus("pending");
    poll();
    const interval = setInterval(() => {
      poll();
    }, 5000);
    return () => {
      clearInterval(interval);
      setIsPolling(false);
    };
  }, [scanId, poll]);
  useEffect(() => {
    if (currentStatus === "done" || currentStatus === "failed") {
      setIsPolling(false);
    }
  }, [currentStatus]);
  return { currentStatus, isPolling, errorMessage };
};