
import { useEffect, useState } from 'react'

const MODES = [
  { id: 'ask', label: 'Ask GEO', description: 'Evidence-grounded geological answers' },
  { id: 'discrepancies', label: 'Find conflicts', description: 'Detect inconsistent document facts' },
  { id: 'compare', label: 'Compare files', description: 'Compare facts across reports' },
]

const panel = 'rounded-2xl border border-[#D6AD55]/20 bg-[#11110f]/90 shadow-[0_16px_45px_rgba(0,0,0,.22)]'
const goldButton = 'rounded-xl border border-[#D6AD55]/50 bg-gradient-to-r from-[#D6AD55] to-[#A77B2D] px-5 py-3 text-sm font-semibold text-[#11100c] transition hover:brightness-110 disabled:opacity-40'
const quietButton = 'rounded-xl border border-[#D6AD55]/20 bg-white/[0.025] px-4 py-3 text-sm font-medium text-[#e8dfca] transition hover:border-[#D6AD55]/60 hover:bg-[#D6AD55]/[0.07]'

function Source({ item }) {
  return (
    <li className="rounded-xl border border-white/[0.07] bg-black/20 p-3 text-sm text-[#e8e1d2]">
      <p className="leading-6">“{item.source_text}”</p>
      <span className="mt-2 block text-xs text-[#D6AD55]">
        {item.filename}{item.page_number ? ` · Page ${item.page_number}` : ''}
      </span>
    </li>
  )
}


export default function GeoAssistant({ apiBase, getToken }) {
  const [documents, setDocuments] = useState([])
  const [selected, setSelected] = useState([])
  const [mode, setMode] = useState('ask')
  const [question, setQuestion] = useState('')
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const call = async (path, body) => {
    const token = getToken()
    if (!token) throw new Error('Your session has expired. Please sign in again.')

    const response = await fetch(`${apiBase}/geo/${path}`, {
      method: body ? 'POST' : 'GET',
      headers: {
        Authorization: `Bearer ${token}`,
        'Content-Type': 'application/json',
      },
      body: body ? JSON.stringify(body) : undefined,
    })

    const data = await response.json().catch(() => ({}))

    if (!response.ok) {
      throw new Error(typeof data.detail === 'string' ? data.detail : 'The request could not be completed.')
    }

    return data
  }

  useEffect(() => {
    let active = true

    call('documents')
      .then((data) => {
        if (active) {
          setDocuments(Array.isArray(data.documents) ? data.documents : [])
        }
      })
      .catch((reason) => {
        if (active) setError(reason.message)
      })

    return () => {
      active = false
    }
  }, []) // eslint-disable-line react-hooks/exhaustive-deps

  const change = (next) => {
    setMode(next)
    setResult(null)
    setError('')
  }

  const toggle = (id) => {
    setResult(null)
    setSelected((ids) =>
      ids.includes(id)
        ? ids.filter((value) => value !== id)
        : [...ids, id]
    )
  }

  const chooseQuickAction = (nextMode, prompt = '') => {
    change(nextMode)
    if (prompt) setQuestion(prompt)
  }

  const run = async () => {
    setBusy(true)
    setError('')
    setResult(null)

    try {
      const body = {
        analysis_ids: selected,
        ...(mode === 'ask' ? { question: question.trim() } : {}),
      }

      setResult({
        mode,
        data: await call(mode, body),
      })
    } catch (reason) {
      setError(reason.message || 'The GEO Assistant could not complete this request.')
    } finally {
      setBusy(false)
    }
  }

  const disabled =
    busy ||
    (mode === 'ask' && question.trim().length < 3) ||
    (mode === 'compare' && selected.length < 2)

  const activeMode = MODES.find((item) => item.id === mode)

  return (
    <div className="geo-page mx-auto max-w-7xl space-y-6">

      {/* HEADER */}
      <header className={`${panel} geo-illustrated-hero geo-assistant-art relative overflow-hidden p-5 md:p-7`}>
        <div className="absolute -right-16 -top-24 h-64 w-64 rounded-full bg-[#D6AD55]/[0.07] blur-3xl" />

        <div className="relative grid items-center gap-5 md:grid-cols-1">
          <div>
            <span className="inline-flex items-center gap-2 rounded-full border border-[#D6AD55]/30 bg-[#D6AD55]/[0.07] px-3 py-1.5 text-[11px] font-semibold tracking-[.18em] text-[#F3D58A]">
              <span className="h-1.5 w-1.5 rounded-full bg-[#D6AD55]" />
              GEO INTELLIGENCE SYSTEM
            </span>

            <h2 className="mt-4 text-2xl font-bold tracking-tight text-[#F7F0df] md:text-3xl">
              GEO Assistant
            </h2>

            <p className="mt-2 max-w-2xl text-sm leading-7 text-[#aaa393]">
              Ask questions, investigate inconsistencies and compare geological reports using evidence from your analysed documents.
            </p>
          </div>


        </div>
      </header>

      {/* MAIN CONTENT */}
      <div className="grid items-start gap-5 xl:grid-cols-[minmax(0,1fr)_310px]">

        <section className={`${panel} p-5 md:p-6`}>
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <p className="text-xs font-semibold tracking-[.16em] text-[#D6AD55]">
                START A GEO SESSION
              </p>

              <h3 className="mt-2 text-lg font-semibold text-[#f5efdf]">
                {activeMode?.label}
              </h3>

              <p className="mt-1 text-sm text-[#928b7d]">
                {activeMode?.description}
              </p>
            </div>

            <span className="rounded-full border border-[#D6AD55]/20 px-3 py-1.5 text-xs text-[#D6AD55]">
              {selected.length} selected
            </span>
          </div>

          {/* MODES */}
          <div className="mt-5 grid gap-2 sm:grid-cols-3">
            {MODES.map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => change(item.id)}
                className={`rounded-xl border p-3 text-left transition ${
                  mode === item.id
                    ? 'border-[#D6AD55]/70 bg-[#D6AD55]/[0.09]'
                    : 'border-white/[0.08] bg-white/[0.02] hover:border-[#D6AD55]/35'
                }`}
              >
                <span className={`block text-sm font-semibold ${
                  mode === item.id ? 'text-[#F3D58A]' : 'text-[#e7dfce]'
                }`}>
                  {item.label}
                </span>

                <span className="mt-1 block text-xs leading-5 text-[#8e887b]">
                  {item.description}
                </span>
              </button>
            ))}
          </div>

          {/* DOCUMENT SELECTION */}
          <div className="mt-5 rounded-xl border border-white/[0.07] bg-black/20 p-4">
            <div className="flex items-center justify-between gap-3">
              <div>
                <h4 className="text-sm font-semibold text-[#eee6d5]">
                  Source documents
                </h4>

                <p className="mt-1 text-xs text-[#888273]">
                  Leave all unchecked to use your 20 most recent.
                </p>
              </div>

              <button
                type="button"
                className="text-xs font-semibold text-[#D6AD55]"
                onClick={() => setSelected([])}
              >
                Clear
              </button>
            </div>

            <div className="mt-3 max-h-44 space-y-2 overflow-y-auto pr-1">
              {documents.length === 0 && (
                <p className="py-3 text-sm text-[#8f887b]">
                  No analysed documents yet.
                </p>
              )}

              {documents.map((doc) => (
                <label
                  key={doc.analysis_id}
                  className="flex cursor-pointer items-center gap-3 rounded-lg border border-white/[0.05] px-3 py-2.5 text-sm text-[#d7d0c1] hover:border-[#D6AD55]/30"
                >
                  <input
                    type="checkbox"
                    checked={selected.includes(doc.analysis_id)}
                    onChange={() => toggle(doc.analysis_id)}
                    className="h-4 w-4 accent-[#D6AD55]"
                  />

                  <span className="min-w-0 break-all">
                    {doc.filename}
                    <span className="text-[#827b6e]">
                      {' '}· #{doc.analysis_id}
                    </span>
                  </span>
                </label>
              ))}
            </div>
          </div>

          {/* QUESTION */}
          {mode === 'ask' && (
            <div className="mt-5">
              <label
                htmlFor="geo-assistant-question"
                className="mb-2 block text-sm font-semibold text-[#e9e1d1]"
              >
                Your geological question
              </label>

              <textarea
                id="geo-assistant-question"
                value={question}
                maxLength={500}
                onChange={(event) => setQuestion(event.target.value)}
                placeholder="e.g. What is the depth of borehole BH-KR-001?"
                rows={3}
                className="w-full resize-y rounded-xl border border-[#D6AD55]/20 bg-[#090908] px-4 py-3 text-sm text-[#f4eddd] outline-none placeholder:text-[#716b60] focus:border-[#D6AD55]/70"
              />

              <p className="mt-1 text-right text-xs text-[#777164]">
                {question.length}/500
              </p>
            </div>
          )}

          {error && (
            <p role="alert" className="mt-4 rounded-xl border border-red-400/20 bg-red-500/[0.07] p-3 text-sm text-red-200">
              {error}
            </p>
          )}

          <div className="mt-5 flex flex-wrap items-center justify-between gap-3">
            <p className="text-xs text-[#827b6e]">
              Results are grounded in the selected source documents.
            </p>

            <button
              type="button"
              onClick={run}
              disabled={disabled}
              className={goldButton}
            >
              {busy
                ? 'Analysing…'
                : mode === 'ask'
                  ? 'Ask GEO Assistant'
                  : mode === 'compare'
                    ? 'Compare documents'
                    : 'Find discrepancies'}
            </button>
          </div>
        </section>

        {/* QUICK ACTIONS */}
        <aside className={`${panel} p-5`}>
          <p className="text-xs font-semibold tracking-[.16em] text-[#D6AD55]">
            QUICK ACTIONS
          </p>

          <h3 className="mt-2 text-lg font-semibold text-[#f2ead9]">
            What would you like to explore?
          </h3>

          <div className="mt-4 space-y-2">
            <button
              className={`${quietButton} w-full text-left`}
              onClick={() => chooseQuickAction(
                'ask',
                'Summarise the key geological findings in my analysed documents.'
              )}
            >
              <span className="block font-semibold">Summarise findings</span>
              <span className="mt-1 block text-xs text-[#8c8578]">
                Get a concise evidence-backed overview
              </span>
            </button>

            <button
              className={`${quietButton} w-full text-left`}
              onClick={() => chooseQuickAction(
                'ask',
                'What minerals and rock types are identified in the documents?'
              )}
            >
              <span className="block font-semibold">Identify minerals</span>
              <span className="mt-1 block text-xs text-[#8c8578]">
                Review extracted minerals and rock types
              </span>
            </button>

            <button
              className={`${quietButton} w-full text-left`}
              onClick={() => chooseQuickAction('discrepancies')}
            >
              <span className="block font-semibold">Check data conflicts</span>
              <span className="mt-1 block text-xs text-[#8c8578]">
                Find inconsistent geological values
              </span>
            </button>

            <button
              className={`${quietButton} w-full text-left`}
              onClick={() => chooseQuickAction('compare')}
            >
              <span className="block font-semibold">Compare reports</span>
              <span className="mt-1 block text-xs text-[#8c8578]">
                Select two or more reports to compare
              </span>
            </button>
          </div>

          <div className="mt-5 rounded-xl border border-[#D6AD55]/15 bg-[#D6AD55]/[0.045] p-3">
            <div className="flex items-center gap-2 text-xs font-semibold text-[#F3D58A]">
              <span className="h-2 w-2 rounded-full bg-[#D6AD55]" />
              Evidence-first responses
            </div>

            <p className="mt-2 text-xs leading-5 text-[#918a7d]">
              The assistant uses document evidence and page references. It does not treat unsupported guesses as verified facts.
            </p>
          </div>
        </aside>
      </div>

      {/* ASK RESULTS */}
      {result?.mode === 'ask' && (
        <section className={`${panel} p-5 md:p-6`}>
          <p className="text-xs font-semibold tracking-[.16em] text-[#D6AD55]">
            ASSISTANT RESPONSE
          </p>

          {result.data.grounded ? (
            <div className="mt-3 space-y-3">
              {result.data.answer && (
                <p className="text-sm leading-7 text-[#eee6d5]">
                  {result.data.answer}
                </p>
              )}

              <h4 className="text-sm font-semibold text-[#F3D58A]">
                Supporting evidence
              </h4>

              <ol className="space-y-2">
                {(result.data.evidence || []).map((item, i) => (
                  <Source key={i} item={item} />
                ))}
              </ol>
            </div>
          ) : (
            <p className="mt-3 rounded-xl border border-[#D6AD55]/20 bg-[#D6AD55]/[0.05] p-4 text-sm leading-6 text-[#e9d8aa]">
              {result.data.answer || 'The selected documents do not contain enough evidence to answer this question.'}
            </p>
          )}
        </section>
      )}

      {/* DISCREPANCY RESULTS */}
      {result?.mode === 'discrepancies' && (
        <section className={`${panel} p-5 md:p-6`}>
          <p className="text-xs font-semibold tracking-[.16em] text-[#D6AD55]">
            DISCREPANCY REVIEW
          </p>

          {result.data.total === 0 && (
            <p className="mt-3 text-sm leading-6 text-[#d7cfbf]">
              No conflicts were detected by the automated checks. This does not confirm that the documents are correct.
            </p>
          )}

          <div className="mt-3 space-y-3">
            {(result.data.discrepancies || []).map((item, i) => (
              <article
                key={i}
                className="rounded-xl border border-[#D6AD55]/15 bg-black/20 p-4"
              >
                <h3 className="text-sm font-semibold text-[#F3D58A]">
                  {item.subject}: conflicting {item.field} ({item.severity})
                </h3>

                <ul className="mt-3 space-y-2">
                  {(item.evidence || []).map((source, j) => (
                    <Source key={j} item={source} />
                  ))}
                </ul>
              </article>
            ))}
          </div>
        </section>
      )}

      {/* COMPARISON RESULTS */}
      {result?.mode === 'compare' && (
        <section className={`${panel} overflow-x-auto p-5 md:p-6`}>
          <p className="text-xs font-semibold tracking-[.16em] text-[#D6AD55]">
            CROSS-DOCUMENT COMPARISON
          </p>

          <table className="mt-4 w-full min-w-[520px] text-left text-sm">
            <thead>
              <tr className="border-b border-[#D6AD55]/20">
                <th className="p-3 text-xs font-semibold uppercase tracking-wider text-[#D6AD55]">
                  Category
                </th>

                {(result.data.documents || []).map((doc) => (
                  <th
                    key={doc.analysis_id}
                    className="p-3 text-xs font-semibold text-[#e8dfce]"
                  >
                    {doc.filename}
                  </th>
                ))}
              </tr>
            </thead>

            <tbody>
              {(result.data.categories || []).map((row) => (
                <tr
                  key={row.category}
                  className="border-b border-white/[0.06] align-top"
                >
                  <th className="p-3 font-medium capitalize text-[#c7bfae]">
                    {row.category.replaceAll('_', ' ')}
                  </th>

                  {(row.documents || []).map((doc) => (
                    <td
                      key={doc.analysis_id}
                      className="p-3 text-[#e6dece]"
                    >
                      {doc.values.length === 0
                        ? '—'
                        : doc.values.map(({ value, evidence }) => (
                            <div
                              key={value}
                              title={`${evidence.source_text}${evidence.page_number ? ` (page ${evidence.page_number})` : ''}`}
                              className={`mb-1 ${
                                row.common.includes(value)
                                  ? 'text-[#F3D58A]'
                                  : 'text-[#e6dece]'
                              }`}
                            >
                              {value}
                              {evidence.page_number
                                ? ` (p. ${evidence.page_number})`
                                : ''}
                            </div>
                          ))}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>

          {result.data.categories.length === 0 && (
            <p className="mt-3 text-sm text-[#9b9487]">
              These documents have no extracted facts to compare.
            </p>
          )}

          <p className="mt-3 text-xs text-[#8c8578]">
            Gold values appear in every selected document.
          </p>
        </section>
      )}
    </div>
  )
}
