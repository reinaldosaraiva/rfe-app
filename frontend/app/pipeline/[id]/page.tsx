"use client"

import { use } from "react"
import Link from "next/link"
import { Header } from "@/components/layout/header"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Progress } from "@/components/ui/progress"
import { Stepper } from "@/components/pipeline/stepper"
import { useJob, useCancelJob } from "@/lib/hooks/use-pipeline"
import { formatDate } from "@/lib/utils"
import { ArrowLeft, ClipboardList, X } from "lucide-react"

const PIPELINE_STEPS = [
  { id: "upload", name: "Upload" },
  { id: "ingest", name: "Ingestao" },
  { id: "extract", name: "Extracao" },
  { id: "validate", name: "Validacao" },
  { id: "generate", name: "Geracao" },
  { id: "complete", name: "Completo" },
]

const statusVariants: Record<string, "default" | "secondary" | "success" | "destructive"> = {
  pending: "secondary",
  running: "default",
  completed: "success",
  failed: "destructive",
}

export default function JobDetailPage({
  params,
}: {
  params: Promise<{ id: string }>
}) {
  const { id } = use(params)
  const { data: job, isLoading } = useJob(id)
  const cancelMutation = useCancelJob()

  if (isLoading) {
    return (
      <div className="flex flex-col">
        <Header title="Pipeline" />
        <div className="flex-1 p-6">
          <div className="h-64 animate-pulse rounded bg-muted" />
        </div>
      </div>
    )
  }

  if (!job) {
    return (
      <div className="flex flex-col">
        <Header title="Pipeline" />
        <div className="flex-1 p-6">
          <p>Job nao encontrado.</p>
        </div>
      </div>
    )
  }

  const steps = PIPELINE_STEPS.map((step) => {
    let status: "pending" | "running" | "completed" | "failed" = "pending"
    if (job.steps_completed?.includes(step.id)) {
      status = "completed"
    } else if (job.current_step === step.id) {
      status = job.status === "failed" ? "failed" : "running"
    }
    return { ...step, status }
  })

  return (
    <div className="flex flex-col">
      <Header title="Status do Pipeline" />
      <div className="flex-1 p-6">
        <div className="mb-6">
          <Link href="/pipeline">
            <Button variant="ghost" size="sm">
              <ArrowLeft className="mr-2 h-4 w-4" />
              Voltar
            </Button>
          </Link>
        </div>

        <div className="space-y-6">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <div>
                <CardTitle>Job {job.job_id.slice(0, 8)}</CardTitle>
                <p className="text-sm text-muted-foreground">
                  {job.jurisdiction} / {job.domain}
                </p>
              </div>
              <Badge variant={statusVariants[job.status]} className="text-sm">
                {job.status}
              </Badge>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="overflow-x-auto py-4">
                <Stepper steps={steps} currentStep={job.current_step} />
              </div>

              <div className="space-y-2">
                <div className="flex items-center justify-between text-sm">
                  <span>Progresso</span>
                  <span>{job.progress}%</span>
                </div>
                <Progress value={job.progress} />
              </div>

              {job.error && (
                <div className="rounded-lg bg-destructive/10 p-4 text-sm text-destructive">
                  <p className="font-medium">Erro:</p>
                  <p>{job.error}</p>
                </div>
              )}

              <div className="grid gap-4 md:grid-cols-2">
                <div>
                  <p className="text-sm font-medium text-muted-foreground">
                    Criado em
                  </p>
                  <p>{formatDate(job.created_at)}</p>
                </div>
                <div>
                  <p className="text-sm font-medium text-muted-foreground">
                    Atualizado em
                  </p>
                  <p>{formatDate(job.updated_at)}</p>
                </div>
              </div>

              {job.results && (
                <div className="rounded-lg bg-muted p-4">
                  <p className="mb-3 font-medium">Resultados</p>
                  <div className="grid gap-2 md:grid-cols-4">
                    <div>
                      <p className="text-2xl font-bold">
                        {job.results.obligations_count}
                      </p>
                      <p className="text-xs text-muted-foreground">Obrigacoes</p>
                    </div>
                    <div>
                      <p className="text-2xl font-bold">
                        {job.results.user_stories_count}
                      </p>
                      <p className="text-xs text-muted-foreground">User Stories</p>
                    </div>
                    <div>
                      <p className="text-2xl font-bold">
                        {job.results.test_cases_count}
                      </p>
                      <p className="text-xs text-muted-foreground">Test Cases</p>
                    </div>
                    <div>
                      <p className="text-2xl font-bold">
                        {job.results.business_rules_count}
                      </p>
                      <p className="text-xs text-muted-foreground">
                        Business Rules
                      </p>
                    </div>
                  </div>
                </div>
              )}

              <div className="flex gap-2">
                {(job.status === "pending" || job.status === "running") && (
                  <Button
                    variant="destructive"
                    onClick={() => cancelMutation.mutate(job.job_id)}
                  >
                    <X className="mr-2 h-4 w-4" />
                    Cancelar Job
                  </Button>
                )}
                {job.status === "completed" && (
                  <Link href="/obligations">
                    <Button>
                      <ClipboardList className="mr-2 h-4 w-4" />
                      Ver Obrigacoes
                    </Button>
                  </Link>
                )}
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  )
}
