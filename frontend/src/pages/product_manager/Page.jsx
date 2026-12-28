import React from "react"
import Newspaper from "../../Newspaper"

const presentation = {
  role: "product_manager",
  headline: "Product report",
  guideTitle: "Product roadmap",
  guideDescription: "Review feature and story delivery, overdue targets, predecessor links and releases. A release label identifies linked work. It does not establish a launch date.",
}

export default function Page() {
  return <Newspaper presentation={presentation}/>
}
