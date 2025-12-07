"use client"

import Link from "next/link"
import { Header } from "@/components/layout/header"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Progress } from "@/components/ui/progress"
import { useJobs, useCancelJob } from "@/lib/hooks/use-pipeline"
import { formatDate } from "@/lib/utils"
import { Eye, X, Zap, Upload } from "lucide-react"

const statusVariants: Record<string, "default" | "secondary" | "success" | "destructive"> = {
  pending: "secondary",
  running: "default",
  completed: "success",
  failed: "destructive",
}

const statusLabels: Record<string, string> = {
  pending: "Pendente",
  running: "Executando",
  completed: "Completo",
  failed: "Falhou",
}

export default function PipelinePage() {
  const { data: jobs, isLoading } = useJobs()
  const cancelMutation = useCancelJob()

  return (
    <div className="flex flex-col">
      <Header title="Pipeline" />
      <div className="flex-1 p-6">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle>Jobs do Pipeline</CardTitle>
            <Link href="/upload">
              <Button>
                <Upload className="mr-2 h-4 w-4" />
                Novo Processamento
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
            ) : !jobs?.length ? (
              <div className="flex flex-col items-center justify-center py-12 text-center">
                <Zap className="h-12 w-12 text-muted-foreground" />
                <h3 className="mt-4 text-lg font-medium">Nenhum job</h3>
                <p className="mt-2 text-sm text-muted-foreground">
                  Faca upload de um documento para iniciar um job.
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
                    <TableHead>Job ID</TableHead>
                    <TableHead>Jurisdicao</TableHead>
                    <TableHead>Dominio</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Progresso</TableHead>
                    <TableHead>Etapa</TableHead>
                    <TableHead>Criado em</TableHead>
                    <TableHead className="text-right">Acoes</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {jobs.map((job) => (
                    <TableRow key={job.job_id}>
                      <TableCell className="font-mono text-sm">
                        {job.job_id.slice(0, 8)}
                      </TableCell>
                      <TableCell className="capitalize">{job.jurisdiction}</TableCell>
                      <TableCell className="capitalize">{job.domain}</TableCell>
                      <TableCell>
                        <Badge variant={statusVariants[job.status]}>
                          {statusLabels[job.status]}
                        </Badge>
                      </TableCell>
                      <TableCell>
                        <div className="flex items-center gap-2">
                          <Progress value={job.progress} className="w-20" />
                          <span className="text-xs text-muted-foreground">
                            {job.progress}%
                          </span>
                        </div>
                      </TableCell>
                      <TableCell className="capitalize">{job.current_step}</TableCell>
                      <TableCell>{formatDate(job.created_at)}</TableCell>
                      <TableCell className="text-right">
                        <div className="flex justify-end gap-2">
                          <Link href={`/pipeline/${job.job_id}`}>
                            <Button variant="ghost" size="icon">
                              <Eye className="h-4 w-4" />
                            </Button>
                          </Link>
                          {(job.status === "pending" || job.status === "running") && (
                            <Button
                              variant="ghost"
                              size="icon"
                              onClick={() => cancelMutation.mutate(job.job_id)}
                            >
                              <X className="h-4 w-4" />
                            </Button>
                          )}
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
