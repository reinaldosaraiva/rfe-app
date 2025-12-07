"use client"

import { cn } from "@/lib/utils"
import { Check, Loader2 } from "lucide-react"

interface Step {
  id: string
  name: string
  status: "pending" | "running" | "completed" | "failed"
}

interface StepperProps {
  steps: Step[]
  currentStep?: string
}

export function Stepper({ steps }: StepperProps) {
  return (
    <div className="flex items-center justify-between">
      {steps.map((step, index) => (
        <div key={step.id} className="flex items-center">
          <div className="flex flex-col items-center">
            <div
              className={cn(
                "flex h-10 w-10 items-center justify-center rounded-full border-2 transition-colors",
                step.status === "completed" && "border-green-500 bg-green-500 text-white",
                step.status === "running" && "border-primary bg-primary text-primary-foreground",
                step.status === "failed" && "border-destructive bg-destructive text-destructive-foreground",
                step.status === "pending" && "border-muted-foreground/30 text-muted-foreground"
              )}
            >
              {step.status === "completed" ? (
                <Check className="h-5 w-5" />
              ) : step.status === "running" ? (
                <Loader2 className="h-5 w-5 animate-spin" />
              ) : step.status === "failed" ? (
                <span className="text-sm font-bold">!</span>
              ) : (
                <span className="text-sm font-medium">{index + 1}</span>
              )}
            </div>
            <span
              className={cn(
                "mt-2 text-xs font-medium",
                step.status === "completed" && "text-green-500",
                step.status === "running" && "text-primary",
                step.status === "failed" && "text-destructive",
                step.status === "pending" && "text-muted-foreground"
              )}
            >
              {step.name}
            </span>
          </div>
          {index < steps.length - 1 && (
            <div
              className={cn(
                "mx-2 h-0.5 w-16 transition-colors",
                step.status === "completed" ? "bg-green-500" : "bg-muted"
              )}
            />
          )}
        </div>
      ))}
    </div>
  )
}
