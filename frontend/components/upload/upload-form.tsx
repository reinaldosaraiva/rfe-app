"use client"

import { useState } from "react"
import { useRouter } from "next/navigation"
import { Dropzone } from "./dropzone"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { useUploadDocument } from "@/lib/hooks/use-documents"
import { useStartPipeline } from "@/lib/hooks/use-pipeline"
import { Loader2 } from "lucide-react"

const jurisdictions = [
  { value: "federal", label: "Federal" },
  { value: "estadual", label: "Estadual" },
  { value: "municipal", label: "Municipal" },
]

const domains = [
  { value: "licitacoes", label: "Licitacoes e Contratos" },
  { value: "tributario", label: "Tributario" },
  { value: "trabalhista", label: "Trabalhista" },
  { value: "ambiental", label: "Ambiental" },
  { value: "regulatorio", label: "Regulatorio" },
  { value: "outros", label: "Outros" },
]

export function UploadForm() {
  const router = useRouter()
  const [file, setFile] = useState<File | null>(null)
  const [jurisdiction, setJurisdiction] = useState("")
  const [domain, setDomain] = useState("")
  const [description, setDescription] = useState("")

  const uploadMutation = useUploadDocument()
  const startPipelineMutation = useStartPipeline()

  const isLoading = uploadMutation.isPending || startPipelineMutation.isPending
  const canSubmit = file && jurisdiction && domain && !isLoading

  const handleSubmit = async () => {
    if (!file || !jurisdiction || !domain) return

    try {
      const doc = await uploadMutation.mutateAsync({
        file,
        jurisdiction,
        domain,
        description: description || undefined,
      })

      const job = await startPipelineMutation.mutateAsync({
        doc_id: doc.doc_id,
        jurisdiction,
        domain,
      })

      router.push(`/pipeline/${job.job_id}`)
    } catch (error) {
      console.error("Upload failed:", error)
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Upload de Documento</CardTitle>
      </CardHeader>
      <CardContent className="space-y-6">
        <Dropzone
          onFileSelect={setFile}
          selectedFile={file}
          onClear={() => setFile(null)}
        />

        <div className="grid gap-4 md:grid-cols-2">
          <div className="space-y-2">
            <label className="text-sm font-medium">Jurisdicao</label>
            <Select value={jurisdiction} onValueChange={setJurisdiction}>
              <SelectTrigger>
                <SelectValue placeholder="Selecione a jurisdicao" />
              </SelectTrigger>
              <SelectContent>
                {jurisdictions.map((j) => (
                  <SelectItem key={j.value} value={j.value}>
                    {j.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <div className="space-y-2">
            <label className="text-sm font-medium">Dominio</label>
            <Select value={domain} onValueChange={setDomain}>
              <SelectTrigger>
                <SelectValue placeholder="Selecione o dominio" />
              </SelectTrigger>
              <SelectContent>
                {domains.map((d) => (
                  <SelectItem key={d.value} value={d.value}>
                    {d.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </div>

        <div className="space-y-2">
          <label className="text-sm font-medium">Descricao (opcional)</label>
          <Input
            placeholder="Descricao do documento..."
            value={description}
            onChange={(e) => setDescription(e.target.value)}
          />
        </div>

        <div className="flex justify-end gap-2">
          <Button
            variant="outline"
            onClick={() => {
              setFile(null)
              setJurisdiction("")
              setDomain("")
              setDescription("")
            }}
          >
            Limpar
          </Button>
          <Button onClick={handleSubmit} disabled={!canSubmit}>
            {isLoading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
            Fazer Upload e Processar
          </Button>
        </div>
      </CardContent>
    </Card>
  )
}
