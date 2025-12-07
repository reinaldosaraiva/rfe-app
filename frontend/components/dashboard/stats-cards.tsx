"use client"

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { ClipboardList, FileText, CheckCircle2, Activity } from "lucide-react"
import type { ObligationStats } from "@/lib/types"

interface StatsCardsProps {
  stats?: ObligationStats
  jobsCount?: number
  documentsCount?: number
  isLoading?: boolean
}

export function StatsCards({
  stats,
  jobsCount = 0,
  documentsCount = 0,
  isLoading,
}: StatsCardsProps) {
  const cards = [
    {
      title: "Obrigacoes",
      value: stats?.total || 0,
      icon: ClipboardList,
      description: "Total extraidas",
    },
    {
      title: "Documentos",
      value: documentsCount,
      icon: FileText,
      description: "PDFs processados",
    },
    {
      title: "Confianca Media",
      value: stats?.avg_confidence ? `${(stats.avg_confidence * 100).toFixed(0)}%` : "0%",
      icon: CheckCircle2,
      description: "Score de confianca",
    },
    {
      title: "Jobs",
      value: jobsCount,
      icon: Activity,
      description: "Pipelines executados",
    },
  ]

  return (
    <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
      {cards.map((card) => (
        <Card key={card.title}>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">{card.title}</CardTitle>
            <card.icon className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            {isLoading ? (
              <div className="h-8 w-20 animate-pulse rounded bg-muted" />
            ) : (
              <>
                <div className="text-2xl font-bold">{card.value}</div>
                <p className="text-xs text-muted-foreground">
                  {card.description}
                </p>
              </>
            )}
          </CardContent>
        </Card>
      ))}
    </div>
  )
}
