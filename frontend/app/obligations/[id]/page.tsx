"use client"

import { use } from "react"
import Link from "next/link"
import { Header } from "@/components/layout/header"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Separator } from "@/components/ui/separator"
import { useObligation } from "@/lib/hooks/use-obligations"
import { ArrowLeft, FileText } from "lucide-react"

const priorityVariants: Record<string, "destructive" | "warning" | "default" | "secondary"> = {
  CRITICAL: "destructive",
  HIGH: "warning",
  MEDIUM: "default",
  LOW: "secondary",
}

export default function ObligationDetailPage({
  params,
}: {
  params: Promise<{ id: string }>
}) {
  const { id } = use(params)
  const { data: obligation, isLoading } = useObligation(id)

  if (isLoading) {
    return (
      <div className="flex flex-col">
        <Header title="Obrigacao" />
        <div className="flex-1 p-6">
          <div className="h-64 animate-pulse rounded bg-muted" />
        </div>
      </div>
    )
  }

  if (!obligation) {
    return (
      <div className="flex flex-col">
        <Header title="Obrigacao" />
        <div className="flex-1 p-6">
          <p>Obrigacao nao encontrada.</p>
        </div>
      </div>
    )
  }

  return (
    <div className="flex flex-col">
      <Header title="Detalhes da Obrigacao" />
      <div className="flex-1 p-6">
        <div className="mb-6">
          <Link href="/obligations">
            <Button variant="ghost" size="sm">
              <ArrowLeft className="mr-2 h-4 w-4" />
              Voltar
            </Button>
          </Link>
        </div>

        <Card>
          <CardHeader className="flex flex-row items-start justify-between">
            <div>
              <CardTitle>{obligation.titulo || obligation.tipo}</CardTitle>
              <p className="text-sm text-muted-foreground">
                ID: {obligation.obrigacao_id}
              </p>
            </div>
            <div className="flex gap-2">
              <Badge variant="outline">{obligation.tipo}</Badge>
              <Badge variant={priorityVariants[obligation.prioridade]}>
                {obligation.prioridade}
              </Badge>
            </div>
          </CardHeader>
          <CardContent className="space-y-6">
            <div>
              <p className="text-sm font-medium text-muted-foreground">
                Descricao
              </p>
              <p className="mt-2 whitespace-pre-wrap">{obligation.descricao}</p>
            </div>

            <Separator />

            <div className="grid gap-4 md:grid-cols-2">
              <div>
                <p className="text-sm font-medium text-muted-foreground">
                  Artigo de Referencia
                </p>
                <p>{obligation.artigo_referencia}</p>
              </div>
              <div>
                <p className="text-sm font-medium text-muted-foreground">
                  Confianca
                </p>
                <div className="flex items-center gap-2">
                  <div className="h-2 w-24 overflow-hidden rounded-full bg-muted">
                    <div
                      className="h-full bg-primary"
                      style={{ width: `${obligation.confianca * 100}%` }}
                    />
                  </div>
                  <span>{(obligation.confianca * 100).toFixed(0)}%</span>
                </div>
              </div>
            </div>

            {obligation.prazo && (
              <div>
                <p className="text-sm font-medium text-muted-foreground">
                  Prazo
                </p>
                <p>{obligation.prazo}</p>
              </div>
            )}

            {obligation.penalidade && (
              <div>
                <p className="text-sm font-medium text-muted-foreground">
                  Penalidade
                </p>
                <p>{obligation.penalidade}</p>
              </div>
            )}

            <Separator />

            <div>
              <p className="text-sm font-medium text-muted-foreground">
                Sistemas Afetados
              </p>
              <div className="mt-2 flex flex-wrap gap-2">
                {obligation.sistemas_afetados?.length ? (
                  obligation.sistemas_afetados.map((sistema) => (
                    <Badge key={sistema} variant="secondary">
                      {sistema}
                    </Badge>
                  ))
                ) : (
                  <p className="text-sm text-muted-foreground">
                    Nenhum sistema identificado
                  </p>
                )}
              </div>
            </div>

            <div>
              <p className="text-sm font-medium text-muted-foreground">
                Documento Fonte
              </p>
              <div className="mt-2 flex items-center gap-2">
                <FileText className="h-4 w-4 text-muted-foreground" />
                <span>{obligation.fonte_doc}</span>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
