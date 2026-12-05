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
    type: "text" | "match",
    content: string;
    replacement?: string
}
export const getTextParts = (actualText: string, pattern: RegExp | null) => {
    let result: TextPart[] = []

    if (!pattern) {
        return [
            {
                type: "text",
                content: actualText
            }
        ]
    }

    const matches = [...actualText.matchAll(pattern)];
    let rawText = actualText
    matches.forEach((l) => rawText = rawText.replace(l.toString(), "#"))
    const rawParts = rawText.split("#")
    rawParts.forEach((value) => {
        if (value) {
            const nextMatch = matches[result.length]
            result.push({
                "type": "text",
                "content": value
            })
            if (nextMatch) {
                result.push({
                    "type": "match",
                    "content": nextMatch.toString()
                })
            }
        }
    })
    return result
}