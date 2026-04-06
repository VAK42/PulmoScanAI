"use client";
import { useCallback, useState } from "react";
import { useDropzone } from "react-dropzone";
import { useI18nStore } from "@/store/i18nStore";
interface UploadZoneProps {
  onFileSelect: (file: File) => void;
  scanType: "3d" | "2d";
}
export default function UploadZone({ onFileSelect, scanType }: UploadZoneProps) {
  const { t } = useI18nStore();
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const onDrop = useCallback((acceptedFiles: File[]) => {
    if (acceptedFiles.length > 0) {
      setSelectedFile(acceptedFiles[0]);
      onFileSelect(acceptedFiles[0]);
    }
  }, [onFileSelect]);
  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: scanType === "3d" ? {
      "application/zip": [".zip"],
      "application/x-zip-compressed": [".zip"]
    } : {
      "application/dicom": [".dcm"],
      "application/x-mhd": [".mhd"],
      "application/zip": [".zip"],
      "image/png": [".png"],
      "image/jpeg": [".jpg", ".jpeg"]
    },
    maxSize: 50 * 1024 * 1024,
    multiple: false
  });
  return (
    <div
      {...getRootProps()}
      className={`relative border-2 border-dashed rounded p-12 text-center cursor-pointer transition-all duration-300 group ${isDragActive ? "border-teal-500 dark:border-teal-400 bg-teal-50 dark:bg-teal-900/20 scale-[1.02]" : selectedFile ? "border-teal-500/50 dark:border-teal-400/50 bg-teal-50/50 dark:bg-teal-900/10" : "border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 hover:border-teal-500/50 dark:hover:border-teal-400/50 hover:bg-teal-50/50 dark:hover:bg-teal-900/10"}`}
    >
      <input {...getInputProps()} />
      <div className="flex flex-col items-center gap-4">
        <div className={`w-20 h-20 rounded flex items-center justify-center transition-all duration-300 group-hover:scale-110 ${selectedFile ? "bg-teal-100 dark:bg-teal-900/30 text-teal-600 dark:text-teal-400" : "bg-slate-100 dark:bg-slate-800 text-slate-400 dark:text-slate-500"}`}>
          {selectedFile ? (
            <svg className="w-10 h-10" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
            </svg>
          ) : (
            <svg className="w-10 h-10" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
            </svg>
          )}
        </div>
        {selectedFile ? (
          <div>
            <p className="text-lg text-teal-600 dark:text-teal-400 font-medium">{selectedFile.name}</p>
            <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">{(selectedFile.size / 1024 / 1024).toFixed(2)} MB</p>
          </div>
        ) : (
          <div>
            <p className="text-lg text-slate-700 dark:text-slate-300 font-medium">
              {isDragActive ? t("up.zone.drop") : t("up.zone.drag")}
            </p>
            <p className="text-sm text-slate-500 dark:text-slate-400 mt-2">
              <span className="text-teal-600 dark:text-teal-400 font-medium hover:underline transition-all duration-300">{t("up.zone.browse")}</span>
            </p>
            <div className="flex flex-wrap gap-2 justify-center mt-4">
              {(scanType === "3d" ? [".zip"] : [".dcm", ".mhd", ".zip", ".png", ".jpg"]).map((ext) => (
                <span key={ext} className="px-2 py-1 rounded bg-white dark:bg-slate-800 text-xs text-slate-600 dark:text-slate-400 border border-slate-200 dark:border-slate-700 shadow-sm">
                  {ext}
                </span>
              ))}
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-3">{t("up.zone.max")}</p>
          </div>
        )}
      </div>
    </div>
  )
}