"use client"

import { use } from "react"
import Link from "next/link"
import { Header } from "@/components/layout/header"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Separator } from "@/components/ui/separator"
import { useDocument } from "@/lib/hooks/use-documents"
import { formatDate, formatFileSize } from "@/lib/utils"
import { ArrowLeft, FileText, Zap } from "lucide-react"

const statusVariants: Record<string, "default" | "secondary" | "success" | "warning" | "destructive"> = {
  pending: "secondary",
  ingesting: "default",
  ingested: "success",
  extracting: "warning",
  extracted: "success",
  error: "destructive",
}

export default function DocumentDetailPage({
  params,
}: {
  params: Promise<{ id: string }>
}) {
  const { id } = use(params)
  const { data: doc, isLoading } = useDocument(id)

  if (isLoading) {
    return (
      <div className="flex flex-col">
        <Header title="Documento" />
        <div className="flex-1 p-6">
          <div className="h-64 animate-pulse rounded bg-muted" />
        </div>
      </div>
    )
  }

  if (!doc) {
    return (
      <div className="flex flex-col">
        <Header title="Documento" />
        <div className="flex-1 p-6">
          <p>Documento nao encontrado.</p>
        </div>
      </div>
    )
  }

  return (
    <div className="flex flex-col">
      <Header title="Detalhes do Documento" />
      <div className="flex-1 p-6">
        <div className="mb-6">
          <Link href="/documents">
            <Button variant="ghost" size="sm">
              <ArrowLeft className="mr-2 h-4 w-4" />
              Voltar
            </Button>
          </Link>
        </div>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary/10">
                <FileText className="h-5 w-5 text-primary" />
              </div>
              <div>
                <CardTitle>{doc.filename}</CardTitle>
                <p className="text-sm text-muted-foreground">
                  ID: {doc.doc_id}
                </p>
              </div>
            </div>
            <Badge variant={statusVariants[doc.status]}>{doc.status}</Badge>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="grid gap-4 md:grid-cols-2">
              <div>
                <p className="text-sm font-medium text-muted-foreground">
                  Jurisdicao
                </p>
                <p className="capitalize">{doc.jurisdiction}</p>
              </div>
              <div>
                <p className="text-sm font-medium text-muted-foreground">
                  Dominio
                </p>
                <p className="capitalize">{doc.domain}</p>
              </div>
              <div>
                <p className="text-sm font-medium text-muted-foreground">
                  Tamanho
                </p>
                <p>{formatFileSize(doc.file_size)}</p>
              </div>
              <div>
                <p className="text-sm font-medium text-muted-foreground">
                  Upload em
                </p>
                <p>{formatDate(doc.uploaded_at)}</p>
              </div>
            </div>

            {doc.description && (
              <>
                <Separator />
                <div>
                  <p className="text-sm font-medium text-muted-foreground">
                    Descricao
                  </p>
                  <p>{doc.description}</p>
                </div>
              </>
            )}

            <Separator />

            <div className="flex gap-2">
              <Link href={`/pipeline?doc_id=${doc.doc_id}`}>
                <Button>
                  <Zap className="mr-2 h-4 w-4" />
                  Ver Pipeline
                </Button>
              </Link>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
