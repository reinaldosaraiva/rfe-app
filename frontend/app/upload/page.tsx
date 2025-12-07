"use client"

import { Header } from "@/components/layout/header"
import { UploadForm } from "@/components/upload/upload-form"

export default function UploadPage() {
  return (
    <div className="flex flex-col">
      <Header title="Upload de Documento" />
      <div className="flex-1 p-6">
        <div className="mx-auto max-w-2xl">
          <UploadForm />
        </div>
      </div>
    </div>
  )
}
