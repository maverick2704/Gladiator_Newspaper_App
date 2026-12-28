import React from "react"
import Newspaper from "../../Newspaper"

const presentation = {
  role: "scrum_master",
  headline: "Sprint report",
  guideTitle: "Sprint report",
  guideDescription: "Select a team to follow burndown, daily capacity, changes in scope and process checks. Planned daily hours do not account for leave.",
}

export default function Page() {
  return <Newspaper presentation={presentation}/>
}
