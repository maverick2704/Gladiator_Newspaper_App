import React from 'react'
import Newspaper from '../../Newspaper'

const presentation = {
  role: 'agile_team',
  headline: 'Team report',
  guideTitle: 'Team report',
  guideDescription: 'See your assigned team’s open work, completed items, pull requests and Copilot activity. Engineering and AI figures require a team mapping.',
}

export default function Page() {
  return <Newspaper presentation={presentation}/>
}
