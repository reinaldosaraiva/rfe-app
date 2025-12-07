"use client"

import Link from "next/link"
import { Header } from "@/components/layout/header"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { BookOpen, TestTube, FileCode, ArrowRight } from "lucide-react"

const artifacts = [
  {
    title: "User Stories",
    description: "Historias de usuario geradas a partir das obrigacoes extraidas.",
    icon: BookOpen,
    href: "/artifacts/user-stories",
    count: 0,
  },
  {
    title: "Test Cases",
    description: "Casos de teste para validar a implementacao das obrigacoes.",
    icon: TestTube,
    href: "/artifacts/test-cases",
    count: 0,
  },
  {
    title: "Business Rules",
    description: "Regras de negocio derivadas das obrigacoes legais.",
    icon: FileCode,
    href: "/artifacts/business-rules",
    count: 0,
  },
]

export default function ArtifactsPage() {
  return (
    <div className="flex flex-col">
      <Header title="Artefatos" />
      <div className="flex-1 p-6">
        <div className="grid gap-6 md:grid-cols-3">
          {artifacts.map((artifact) => (
            <Card key={artifact.title}>
              <CardHeader>
                <div className="flex items-center gap-3">
                  <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary/10">
                    <artifact.icon className="h-5 w-5 text-primary" />
                  </div>
                  <CardTitle className="text-lg">{artifact.title}</CardTitle>
                </div>
              </CardHeader>
              <CardContent className="space-y-4">
                <p className="text-sm text-muted-foreground">
                  {artifact.description}
                </p>
                <div className="flex items-center justify-between">
                  <span className="text-2xl font-bold">{artifact.count}</span>
                  <Link href={artifact.href}>
                    <Button variant="ghost" size="sm">
                      Ver todos
                      <ArrowRight className="ml-2 h-4 w-4" />
                    </Button>
                  </Link>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>

        <Card className="mt-6">
          <CardHeader>
            <CardTitle>Sobre os Artefatos</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              Os artefatos sao gerados automaticamente a partir das obrigacoes
              extraidas dos documentos regulatorios. Cada tipo de artefato serve
              um proposito especifico no ciclo de desenvolvimento de software:
            </p>
            <ul className="mt-4 space-y-2 text-sm">
              <li>
                <strong>User Stories:</strong> Descrevem funcionalidades do ponto
                de vista do usuario, facilitando o planejamento de sprints.
              </li>
              <li>
                <strong>Test Cases:</strong> Definem cenarios de teste para
                garantir que as obrigacoes foram corretamente implementadas.
              </li>
              <li>
                <strong>Business Rules:</strong> Documentam as regras de negocio
                que devem ser seguidas pelo sistema.
              </li>
            </ul>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
