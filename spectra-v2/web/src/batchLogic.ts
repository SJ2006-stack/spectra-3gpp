export type BatchRow = {
  id: string
  release: string
  scs_khz: string
  configuration: string
  bandwidth_khz: string
}

export type VerifiedCell = {
  scs: number
  kind: number
  value: number
  path: string[]
  row: number
  col: number
}

type BatchScore =
  | { status: 'unresolved'; reason: string; cell?: undefined; candidates?: VerifiedCell[] }
  | { status: 'supported' | 'contradicted'; reason: string; cell: VerifiedCell }

export const BATCH_MAX_ROWS = 500
export const BATCH_MAX_BYTES = 256 * 1024

const inputFields = ['id', 'release', 'scs_khz', 'configuration', 'bandwidth_khz'] as const
const resultFields = [
  'result', 'reason', 'reference_khz', 'source', 'source_row', 'source_column', 'graph_path',
]
const inputHeader = inputFields.join(',')
const resultHeader = [...inputFields, ...resultFields].join(',')

function checkBytes(csv: string): void {
  if (new TextEncoder().encode(csv).length > BATCH_MAX_BYTES) {
    throw new Error(`CSV exceeds the ${BATCH_MAX_BYTES}-byte limit.`)
  }
}

export function parseBatchCsv(csv: string): BatchRow[] {
  checkBytes(csv)
  const records: BatchRow[] = []
  let fields: string[] = []
  let field = ''
  let state: 'plain' | 'quoted' | 'closed' = 'plain'
  let width = 0

  function finishRecord() {
    fields.push(field)
    if (fields.length === 1 && fields[0] === '') {
      fields = []
      field = ''
      state = 'plain'
      return
    }
    if (!width) {
      const header = fields.join(',')
      if ((header !== inputHeader && header !== resultHeader) || fields.length !== header.split(',').length) {
        throw new Error(`Expected CSV header ${inputHeader}.`)
      }
      width = fields.length
    } else {
      if (records.length >= BATCH_MAX_ROWS) throw new Error(`CSV exceeds the ${BATCH_MAX_ROWS}-row limit.`)
      if (fields.length !== width) throw new Error(`CSV record ${records.length + 2} must have ${width} fields.`)
      const [id, release, scs_khz, configuration, bandwidth_khz] = fields
      records.push({ id, release, scs_khz, configuration, bandwidth_khz })
    }
    fields = []
    field = ''
    state = 'plain'
  }

  const text = csv.replace(/^\uFEFF/, '')
  for (let i = 0; i < text.length; i++) {
    const char = text[i]
    if (state === 'quoted') {
      if (char !== '"') {
        field += char
      } else if (text[i + 1] === '"') {
        field += '"'
        i++
      } else {
        state = 'closed'
      }
      continue
    }
    if (char === ',') {
      fields.push(field)
      field = ''
      state = 'plain'
    } else if (char === '\n' || char === '\r') {
      finishRecord()
      if (char === '\r' && text[i + 1] === '\n') i++
    } else if (char === '"' && state === 'plain' && !field) {
      state = 'quoted'
    } else if (char === '"' || state === 'closed') {
      throw new Error(`Unexpected character in CSV record ${width ? records.length + 2 : 1}.`)
    } else {
      field += char
    }
  }
  if (state === 'quoted') throw new Error('Unclosed quoted CSV field.')
  if (fields.length || field || state === 'closed') finishRecord()
  if (!width) throw new Error(`Expected CSV header ${inputHeader}.`)
  return records
}

function decimalKhz(value: string): string | undefined {
  const trimmed = value.trim()
  if (!/^\d+(?:\.\d+)?$/.test(trimmed)) return undefined
  const [whole, fraction = ''] = trimmed.split('.')
  const integer = whole.replace(/^0+(?=\d)/, '')
  const decimal = fraction.replace(/0+$/, '')
  if (decimal) return `${integer}.${decimal}`
  return integer === '0' ? undefined : integer
}

export function scoreBatchRow(row: BatchRow, cells: VerifiedCell[]): BatchScore {
  if (!/^(?:release\s+)?15$/i.test(row.release.trim())) {
    return { status: 'unresolved', reason: 'Only TR 38.811 Release 15 is covered.' }
  }
  const configuration = /^(?:configuration\s+)?(?:type\s+)?([12])$/i.exec(row.configuration.trim())
  const scs = decimalKhz(row.scs_khz)
  if (!configuration) {
    const candidates = cells.filter(c => String(c.scs) === scs)
    if (!row.configuration.trim() && candidates.length > 1) {
      const choices = candidates.map(c => `Type ${c.kind} → ${c.value} kHz`).join(' · ')
      return { status: 'unresolved', reason: `Specify the configuration. ${choices}`, candidates }
    }
    return { status: 'unresolved', reason: 'Enter configuration type 1 or 2.' }
  }
  const bandwidth = decimalKhz(row.bandwidth_khz)
  if (scs === undefined || bandwidth === undefined) {
    return { status: 'unresolved', reason: 'Enter positive numbers for SCS and bandwidth in kHz.' }
  }
  const kind = Number(configuration[1])
  const matches = cells.filter(cell => String(cell.scs) === scs && cell.kind === kind)
  if (matches.length !== 1) {
    return {
      status: 'unresolved',
      reason: matches.length ? 'Multiple verified cells match this configuration.' : 'No verified cell matches this configuration.',
    }
  }
  const [cell] = matches
  return bandwidth === String(cell.value)
    ? { status: 'supported', reason: 'Bandwidth matches the verified cell.', cell }
    : { status: 'contradicted', reason: `The verified cell gives ${cell.value} kHz.`, cell }
}

function csvField(value: string): string {
  // CSV quotes alone do not prevent spreadsheet formula evaluation.
  const safe = /^[\t\r\n]|^\s*[=+\-@＝＋－＠]/u.test(value) ? `'${value}` : value
  return /[",\r\n]/.test(safe) ? `"${safe.replaceAll('"', '""')}"` : safe
}

export function exportBatchCsv(rows: BatchRow[], cells?: VerifiedCell[], source = ''): string {
  if (rows.length > BATCH_MAX_ROWS) throw new Error(`CSV exceeds the ${BATCH_MAX_ROWS}-row limit.`)
  const header = cells ? resultHeader : inputHeader
  const records = rows.map(row => {
    const fields = inputFields.map(field => row[field])
    if (cells) {
      const result = scoreBatchRow(row, cells)
      const { status, reason, cell } = result
      const candidates = result.status === 'unresolved' ? result.candidates : undefined
      fields.push(status, reason, cell ? String(cell.value) : '', cell || candidates ? source : '',
        cell ? String(cell.row) : '', cell ? String(cell.col) : '', cell?.path.join(' → ') ?? candidates?.map(c => c.path.join(' → ')).join(' | ') ?? '')
    }
    return fields.map(csvField).join(',')
  })
  const csv = [header, ...records].join('\r\n') + '\r\n'
  if (!cells) checkBytes(csv)
  return csv
}
