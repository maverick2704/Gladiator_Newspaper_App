import React from "react"
import Newspaper from "../../Newspaper"

const presentation = {
  role: "cxo",
  headline: "Executive report",
  guideTitle: "Executive briefing",
  guideDescription: "Compare delivery against commitments, review backlog and technical debt, and follow Copilot costs. Each team\u2019s comparison includes its data coverage. Billing groups can include multiple teams.",
}

export default function Page() {
  return <Newspaper presentation={presentation}/>
}
