"use client"

import Link from "next/link"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { formatDate } from "@/lib/utils"
import type { PipelineJob } from "@/lib/types"

interface RecentJobsProps {
  jobs?: PipelineJob[]
  isLoading?: boolean
}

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

export function RecentJobs({ jobs = [], isLoading }: RecentJobsProps) {
  return (
    <Card className="col-span-3">
      <CardHeader>
        <CardTitle>Jobs Recentes</CardTitle>
      </CardHeader>
      <CardContent>
        {isLoading ? (
          <div className="space-y-3">
            {[1, 2, 3].map((i) => (
              <div key={i} className="h-12 animate-pulse rounded bg-muted" />
            ))}
          </div>
        ) : jobs.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            Nenhum job encontrado. Faca upload de um documento para comecar.
          </p>
        ) : (
          <div className="space-y-3">
            {jobs.slice(0, 5).map((job) => (
              <Link
                key={job.job_id}
                href={`/pipeline/${job.job_id}`}
                className="flex items-center justify-between rounded-lg border p-3 transition-colors hover:bg-accent"
              >
                <div className="flex items-center gap-3">
                  <div>
                    <p className="text-sm font-medium">{job.job_id.slice(0, 8)}</p>
                    <p className="text-xs text-muted-foreground">
                      {job.jurisdiction} / {job.domain}
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <Badge variant={statusVariants[job.status]}>
                    {statusLabels[job.status]}
                  </Badge>
                  <span className="text-xs text-muted-foreground">
                    {formatDate(job.created_at)}
                  </span>
                </div>
              </Link>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  )
}
