"use client"

import Link from "next/link"
import { Header } from "@/components/layout/header"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { useDocuments, useDeleteDocument } from "@/lib/hooks/use-documents"
import { formatDate, formatFileSize } from "@/lib/utils"
import { FileText, Trash2, Upload, Eye } from "lucide-react"

const statusVariants: Record<string, "default" | "secondary" | "success" | "warning" | "destructive"> = {
  pending: "secondary",
  ingesting: "default",
  ingested: "success",
  extracting: "warning",
  extracted: "success",
  error: "destructive",
}

const statusLabels: Record<string, string> = {
  pending: "Pendente",
  ingesting: "Ingerindo",
  ingested: "Ingerido",
  extracting: "Extraindo",
  extracted: "Extraido",
  error: "Erro",
}

export default function DocumentsPage() {
  const { data: documents, isLoading } = useDocuments()
  const deleteMutation = useDeleteDocument()

  return (
    <div className="flex flex-col">
      <Header title="Documentos" />
      <div className="flex-1 p-6">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle>Lista de Documentos</CardTitle>
            <Link href="/upload">
              <Button>
                <Upload className="mr-2 h-4 w-4" />
                Novo Upload
              </Button>
            </Link>
          </CardHeader>
          <CardContent>
            {isLoading ? (
              <div className="space-y-3">
                {[1, 2, 3].map((i) => (
                  <div key={i} className="h-16 animate-pulse rounded bg-muted" />
                ))}
              </div>
            ) : !documents?.length ? (
              <div className="flex flex-col items-center justify-center py-12 text-center">
                <FileText className="h-12 w-12 text-muted-foreground" />
                <h3 className="mt-4 text-lg font-medium">Nenhum documento</h3>
                <p className="mt-2 text-sm text-muted-foreground">
                  Faca upload de um documento para comecar.
                </p>
                <Link href="/upload" className="mt-4">
                  <Button>
                    <Upload className="mr-2 h-4 w-4" />
                    Upload
                  </Button>
                </Link>
              </div>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Arquivo</TableHead>
                    <TableHead>Jurisdicao</TableHead>
                    <TableHead>Dominio</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Tamanho</TableHead>
                    <TableHead>Data</TableHead>
                    <TableHead className="text-right">Acoes</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {documents.map((doc) => (
                    <TableRow key={doc.doc_id}>
                      <TableCell className="font-medium">
                        <div className="flex items-center gap-2">
                          <FileText className="h-4 w-4 text-muted-foreground" />
                          {doc.filename}
                        </div>
                      </TableCell>
                      <TableCell className="capitalize">{doc.jurisdiction}</TableCell>
                      <TableCell className="capitalize">{doc.domain}</TableCell>
                      <TableCell>
                        <Badge variant={statusVariants[doc.status]}>
                          {statusLabels[doc.status]}
                        </Badge>
                      </TableCell>
                      <TableCell>{formatFileSize(doc.file_size)}</TableCell>
                      <TableCell>{formatDate(doc.uploaded_at)}</TableCell>
                      <TableCell className="text-right">
                        <div className="flex justify-end gap-2">
                          <Link href={`/documents/${doc.doc_id}`}>
                            <Button variant="ghost" size="icon">
                              <Eye className="h-4 w-4" />
                            </Button>
                          </Link>
                          <Button
                            variant="ghost"
                            size="icon"
                            onClick={() => deleteMutation.mutate(doc.doc_id)}
                          >
                            <Trash2 className="h-4 w-4" />
                          </Button>
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
