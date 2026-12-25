import type { Glossary } from "../sdk";

/*
distrochooser
Copyright (C) 2014-2026 Christoph Müller <distrochooser@chmr.eu>

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU Affero General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU Affero General Public License for more details.

You should have received a copy of the GNU Affero General Public License
along with this program.  If not, see <http://www.gnu.org/licenses/>.
*/
export interface TextPart {
    key?: string;
    definition?: string;
    type: "text" | "match",
    content: string;
}
export const getTextPartsWithGlossary = (actualText: string, pattern: RegExp | null, replacements: Glossary[]): TextPart[] => {
    let result: TextPart[] = []

    if (!pattern || actualText.indexOf("glossary:") === -1) {
        return [
            {
                type: "text",
                content: actualText
            }
        ]
    }

    const matches = [...actualText.matchAll(pattern)];
    let rawText = actualText
    matches.forEach(match => {
        const matchText = match[0]
        const index = rawText.indexOf(matchText)
        const textBefore = rawText.substring(0, index)
        let textAfter = rawText.substring(index)

        const key = matchText.replace("glossary:", "")

        result.push({
            "type": "text",
            "content": textBefore,
        })
        const definition = replacements.find(r => r.key == key)
        result.push({
            "type": "match",
            "key": key,
            "content": matchText,
            "definition": definition ? definition.definition : key
        })

        textAfter = textAfter.replace(matchText, "")

        rawText = textAfter
    })
    if (rawText.length > 0) {

        result.push({
            "type": "text",
            "content": rawText
        })
    }
    return result
}