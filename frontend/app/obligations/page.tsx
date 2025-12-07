"use client"

import { useState } from "react"
import Link from "next/link"
import { Header } from "@/components/layout/header"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import {
  useObligations,
  useObligationTypes,
  useSearchObligations,
} from "@/lib/hooks/use-obligations"
import { truncateText } from "@/lib/utils"
import { Search, Eye, Download, ClipboardList, X } from "lucide-react"

const priorityVariants: Record<string, "destructive" | "warning" | "default" | "secondary"> = {
  CRITICAL: "destructive",
  HIGH: "warning",
  MEDIUM: "default",
  LOW: "secondary",
}

export default function ObligationsPage() {
  const [page, setPage] = useState(1)
  const [tipo, setTipo] = useState<string>("")
  const [prioridade, setPrioridade] = useState<string>("")
  const [searchQuery, setSearchQuery] = useState("")
  const [isSearching, setIsSearching] = useState(false)

  const { data: typesData } = useObligationTypes()
  const { data: obligations, isLoading } = useObligations({
    page,
    page_size: 20,
    tipo: tipo || undefined,
    prioridade: prioridade || undefined,
  })
  const { data: searchResults } = useSearchObligations(
    isSearching ? searchQuery : ""
  )

  const displayData = isSearching && searchResults ? searchResults : obligations?.items

  const handleSearch = () => {
    if (searchQuery.length > 2) {
      setIsSearching(true)
    }
  }

  const clearFilters = () => {
    setTipo("")
    setPrioridade("")
    setSearchQuery("")
    setIsSearching(false)
    setPage(1)
  }

  return (
    <div className="flex flex-col">
      <Header title="Obrigacoes" />
      <div className="flex-1 p-6">
        <Card>
          <CardHeader>
            <CardTitle>Lista de Obrigacoes</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex flex-wrap gap-4">
              <div className="flex flex-1 gap-2">
                <Input
                  placeholder="Buscar obrigacoes..."
                  value={searchQuery}
                  onChange={(e) => {
                    setSearchQuery(e.target.value)
                    if (e.target.value.length <= 2) {
                      setIsSearching(false)
                    }
                  }}
                  onKeyDown={(e) => e.key === "Enter" && handleSearch()}
                  className="max-w-sm"
                />
                <Button variant="outline" onClick={handleSearch}>
                  <Search className="h-4 w-4" />
                </Button>
              </div>

              <Select
                value={tipo}
                onValueChange={(v) => {
                  setTipo(v)
                  setIsSearching(false)
                }}
              >
                <SelectTrigger className="w-40">
                  <SelectValue placeholder="Tipo" />
                </SelectTrigger>
                <SelectContent>
                  {typesData?.map((t) => (
                    <SelectItem key={t} value={t}>
                      {t}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>

              <Select
                value={prioridade}
                onValueChange={(v) => {
                  setPrioridade(v)
                  setIsSearching(false)
                }}
              >
                <SelectTrigger className="w-40">
                  <SelectValue placeholder="Prioridade" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="CRITICAL">Critical</SelectItem>
                  <SelectItem value="HIGH">High</SelectItem>
                  <SelectItem value="MEDIUM">Medium</SelectItem>
                  <SelectItem value="LOW">Low</SelectItem>
                </SelectContent>
              </Select>

              {(tipo || prioridade || isSearching) && (
                <Button variant="ghost" onClick={clearFilters}>
                  <X className="mr-2 h-4 w-4" />
                  Limpar
                </Button>
              )}
            </div>

            {isLoading ? (
              <div className="space-y-3">
                {[1, 2, 3].map((i) => (
                  <div key={i} className="h-16 animate-pulse rounded bg-muted" />
                ))}
              </div>
            ) : !displayData?.length ? (
              <div className="flex flex-col items-center justify-center py-12 text-center">
                <ClipboardList className="h-12 w-12 text-muted-foreground" />
                <h3 className="mt-4 text-lg font-medium">
                  Nenhuma obrigacao encontrada
                </h3>
                <p className="mt-2 text-sm text-muted-foreground">
                  Processe um documento para extrair obrigacoes.
                </p>
              </div>
            ) : (
              <>
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>ID</TableHead>
                      <TableHead>Tipo</TableHead>
                      <TableHead className="max-w-md">Descricao</TableHead>
                      <TableHead>Prioridade</TableHead>
                      <TableHead>Confianca</TableHead>
                      <TableHead>Artigo</TableHead>
                      <TableHead className="text-right">Acoes</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {displayData.map((ob) => (
                      <TableRow key={ob.obrigacao_id}>
                        <TableCell className="font-mono text-xs">
                          {ob.obrigacao_id.slice(0, 8)}
                        </TableCell>
                        <TableCell>
                          <Badge variant="outline">{ob.tipo}</Badge>
                        </TableCell>
                        <TableCell className="max-w-md">
                          <p className="line-clamp-2 text-sm">
                            {truncateText(ob.descricao, 150)}
                          </p>
                        </TableCell>
                        <TableCell>
                          <Badge variant={priorityVariants[ob.prioridade]}>
                            {ob.prioridade}
                          </Badge>
                        </TableCell>
                        <TableCell>
                          <div className="flex items-center gap-2">
                            <div className="h-2 w-16 overflow-hidden rounded-full bg-muted">
                              <div
                                className="h-full bg-primary"
                                style={{ width: `${ob.confianca * 100}%` }}
                              />
                            </div>
                            <span className="text-xs text-muted-foreground">
                              {(ob.confianca * 100).toFixed(0)}%
                            </span>
                          </div>
                        </TableCell>
                        <TableCell className="text-xs">
                          {ob.artigo_referencia}
                        </TableCell>
                        <TableCell className="text-right">
                          <Link href={`/obligations/${ob.obrigacao_id}`}>
                            <Button variant="ghost" size="icon">
                              <Eye className="h-4 w-4" />
                            </Button>
                          </Link>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>

                {!isSearching && obligations && obligations.pages > 1 && (
                  <div className="flex items-center justify-between">
                    <p className="text-sm text-muted-foreground">
                      Mostrando {(page - 1) * 20 + 1}-
                      {Math.min(page * 20, obligations.total)} de{" "}
                      {obligations.total}
                    </p>
                    <div className="flex gap-2">
                      <Button
                        variant="outline"
                        size="sm"
                        disabled={page === 1}
                        onClick={() => setPage((p) => p - 1)}
                      >
                        Anterior
                      </Button>
                      <Button
                        variant="outline"
                        size="sm"
                        disabled={page >= obligations.pages}
                        onClick={() => setPage((p) => p + 1)}
                      >
                        Proximo
                      </Button>
                    </div>
                  </div>
                )}
              </>
            )}

            <div className="flex justify-end gap-2 border-t pt-4">
              <Button variant="outline">
                <Download className="mr-2 h-4 w-4" />
                Exportar CSV
              </Button>
              <Button variant="outline">
                <Download className="mr-2 h-4 w-4" />
                Exportar JSON
              </Button>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
