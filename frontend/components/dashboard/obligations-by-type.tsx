"use client"

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Progress } from "@/components/ui/progress"
import type { ObligationStats } from "@/lib/types"

interface ObligationsByTypeProps {
  stats?: ObligationStats
  isLoading?: boolean
}

export function ObligationsByType({ stats, isLoading }: ObligationsByTypeProps) {
  const byType = stats?.by_type || {}
  const total = stats?.total || 0
  const types = Object.entries(byType).sort((a, b) => b[1] - a[1])

  return (
    <Card className="col-span-2">
      <CardHeader>
        <CardTitle>Obrigacoes por Tipo</CardTitle>
      </CardHeader>
      <CardContent>
        {isLoading ? (
          <div className="space-y-4">
            {[1, 2, 3, 4].map((i) => (
              <div key={i} className="space-y-2">
                <div className="h-4 w-32 animate-pulse rounded bg-muted" />
                <div className="h-2 animate-pulse rounded bg-muted" />
              </div>
            ))}
          </div>
        ) : types.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            Nenhuma obrigacao encontrada.
          </p>
        ) : (
          <div className="space-y-4">
            {types.slice(0, 5).map(([type, count]) => {
              const percentage = total > 0 ? (count / total) * 100 : 0
              return (
                <div key={type} className="space-y-2">
                  <div className="flex items-center justify-between text-sm">
                    <span className="font-medium">{type}</span>
                    <span className="text-muted-foreground">
                      {count} ({percentage.toFixed(0)}%)
                    </span>
                  </div>
                  <Progress value={percentage} className="h-2" />
                </div>
              )
            })}
          </div>
        )}
      </CardContent>
    </Card>
  )
}
