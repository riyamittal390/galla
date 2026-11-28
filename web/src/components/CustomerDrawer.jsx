import { useEffect, useState } from 'react'
import { motion } from 'motion/react'
import { BellRing, Check, Copy, HandCoins, LoaderCircle, Receipt, X } from 'lucide-react'
import { api } from '../lib/api'
import { inr, timeAgo } from '../lib/format'
import { useNow } from '../lib/useLiveState'

/** Slide-over customer khata statement: itemized credits, payments, reminder action & copyable summary. */
export default function CustomerDrawer({ customerId, onClose }) {
  const [data, setData] = useState(null)
  const [err, setErr] = useState(null)
  const [sending, setSending] = useState(false)
  const [remindMsg, setRemindMsg] = useState(null)
  const [copied, setCopied] = useState(false)
  const now = useNow()

  async function load() {
    try {
      setErr(null)
      setData(await api.get(`/api/customers/${customerId}/history`))
    } catch (e) {
      setErr(e.message)
    }
  }

  useEffect(() => {
    setData(null)
    setRemindMsg(null)
    load()
  }, [customerId])

  async function sendReminder() {
    setSending(true)
    setRemindMsg(null)
    try {
      const r = await api.post(`/api/customers/${customerId}/remind`, {})
      if (!r.ok) {
        setRemindMsg(r.error || 'Could not send reminder')
      } else {
        setRemindMsg(r.dry_run ? 'Reminder logged (Telegram key not set — dry-run).' : 'Reminder sent on Telegram.')
        await load()
      }
    } catch (e) {
      setRemindMsg(e.message)
    } finally {
      setSending(false)
    }
  }

  async function copyStatement() {
    if (!data) return
    const latestLink = data.reminders?.[0]?.id ? `${data.public_url}/pay/${data.reminders[0].id}` : null
    const lines = [
      `${data.shop} — Khata Statement`,
      `Customer: ${data.customer.name}`,
      `Balance due: ${inr(data.balance)}`,
      '',
      ...data.entries.slice(0, 6).map((e) => {
        const label = e.type === 'payment' ? `Paid (${e.method || 'cash'})` : (e.items.map((i) => `${i.qty} ${i.unit} ${i.name}`.trim()).join(', ') || 'Credit')
        return `${e.type === 'payment' ? '-' : '+'}${inr(e.amount)} · ${label}`
      }),
      ...(latestLink && data.balance > 0 ? ['', `Pay link: ${latestLink}`] : []),
    ]
    try {
      await navigator.clipboard.writeText(lines.join('\n'))
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    } catch {
      setRemindMsg('Copy failed — browser clipboard unavailable')
    }
  }

  return (
    <motion.div
      className="fixed inset-0 z-40 flex justify-end bg-ink/20 backdrop-blur-[1px]"
      initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
      onClick={onClose}
    >
      <motion.aside
        role="dialog"
        aria-label="Customer khata statement"
        initial={{ x: '100%' }} animate={{ x: 0 }} exit={{ x: '100%' }}
        transition={{ type: 'spring', stiffness: 320, damping: 32 }}
        onClick={(e) => e.stopPropagation()}
        className="flex h-full w-full max-w-md flex-col border-l border-line bg-surface shadow-2xl"
      >
        <div className="flex items-center justify-between border-b border-line px-5 py-4">
          <div>
            <div className="label">Khata statement</div>
            <h3 className="mt-0.5 text-[20px] font-bold">{data?.customer?.name || 'Loading…'}</h3>
          </div>
          <button onClick={onClose} aria-label="Close statement" className="grid h-9 w-9 place-items-center rounded-xl text-muted hover:bg-canvas">
            <X size={18} />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto px-5 py-4">
          {err && <div className="rounded-xl border border-bad/30 bg-bad-50 px-3 py-2 text-[13px] text-bad">{err}</div>}
          {!data && !err && (
            <div className="grid h-40 place-items-center text-muted"><LoaderCircle className="animate-spin" size={20} /></div>
          )}
          {data && (
            <>
              <div className="rounded-2xl border border-line bg-canvas p-4">
                <div className="flex items-baseline justify-between">
                  <span className="text-[13px] text-muted">
                    {data.customer.language === 'ta' ? 'Tamil' : 'Hindi'} · {data.balance > 0 ? 'Balance due' : 'Settled'}
                  </span>
                  <span className={`text-[28px] font-bold tracking-tight ${data.balance > 0 ? 'text-ink' : 'text-ok'}`}>
                    {inr(data.balance)}
                  </span>
                </div>
                <div className="mt-3 flex gap-2">
                  <button
                    onClick={sendReminder}
                    disabled={sending || data.balance <= 0}
                    className="flex flex-1 items-center justify-center gap-1.5 rounded-xl bg-brand-500 px-3 py-2.5 text-[13px] font-semibold text-white transition-opacity hover:bg-brand-600 disabled:cursor-not-allowed disabled:opacity-40"
                  >
                    <BellRing size={15} /> {sending ? 'Sending…' : 'Send reminder'}
                  </button>
                  <button
                    onClick={copyStatement}
                    className="flex items-center justify-center gap-1.5 rounded-xl border border-line bg-surface px-3 py-2.5 text-[13px] font-medium text-ink hover:border-brand-200"
                  >
                    {copied ? <><Check size={15} className="text-ok" /> Copied</> : <><Copy size={15} /> Copy</>}
                  </button>
                </div>
                {remindMsg && <p className="mt-2.5 text-[12px] text-muted">{remindMsg}</p>}
              </div>

              <div className="mt-5">
                <div className="label mb-2">Ledger history</div>
                {data.entries.length === 0 ? (
                  <p className="text-[14px] text-subtle">No transactions yet.</p>
                ) : (
                  <ul className="divide-y divide-line rounded-2xl border border-line bg-surface">
                    {data.entries.map((e) => {
                      const isPay = e.type === 'payment'
                      const desc = isPay
                        ? `Payment (${e.method || 'cash'})`
                        : (e.items.map((it) => `${it.qty} ${it.unit} ${it.name}`.trim()).join(', ') || 'Credit entry')
                      return (
                        <li key={e.id} className="flex items-start gap-3 px-4 py-3">
                          <span className={`mt-0.5 grid h-8 w-8 shrink-0 place-items-center rounded-lg ${isPay ? 'bg-ok-50 text-ok' : 'bg-brand-50 text-brand-600'}`}>
                            {isPay ? <HandCoins size={15} /> : <Receipt size={15} />}
                          </span>
                          <div className="min-w-0 flex-1">
                            <div className="text-[14px] font-medium leading-snug text-ink">{desc}</div>
                            <div className="mt-0.5 text-[12px] text-subtle">{timeAgo(e.created_at, now)}</div>
                          </div>
                          <div className={`shrink-0 text-[15px] font-bold ${isPay ? 'text-ok' : 'text-ink'}`}>
                            {isPay ? '−' : '+'}{inr(e.amount)}
                          </div>
                        </li>
                      )
                    })}
                  </ul>
                )}
              </div>
            </>
          )}
        </div>
      </motion.aside>
    </motion.div>
  )
}
