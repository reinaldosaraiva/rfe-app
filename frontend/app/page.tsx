"use client"

import { Header } from "@/components/layout/header"
import { StatsCards } from "@/components/dashboard/stats-cards"
import { RecentJobs } from "@/components/dashboard/recent-jobs"
import { ObligationsByType } from "@/components/dashboard/obligations-by-type"
import { useObligationStats } from "@/lib/hooks/use-obligations"
import { useJobs } from "@/lib/hooks/use-pipeline"
import { useDocuments } from "@/lib/hooks/use-documents"

export default function DashboardPage() {
  const { data: stats, isLoading: statsLoading } = useObligationStats()
  const { data: jobs, isLoading: jobsLoading } = useJobs()
  const { data: documents, isLoading: docsLoading } = useDocuments()

  return (
    <div className="flex flex-col">
      <Header title="Dashboard" />
      <div className="flex-1 space-y-6 p-6">
        <StatsCards
          stats={stats}
          jobsCount={jobs?.length}
          documentsCount={documents?.length}
          isLoading={statsLoading || jobsLoading || docsLoading}
        />
        <div className="grid gap-6 md:grid-cols-5">
          <RecentJobs jobs={jobs} isLoading={jobsLoading} />
          <ObligationsByType stats={stats} isLoading={statsLoading} />
        </div>
      </div>
    </div>
  )
}
