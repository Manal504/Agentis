import React, { useState, useRef, useEffect } from 'react'
import { jsPDF } from 'jspdf'
import './App.css'

const API = 'http://localhost:8000'

const STEPS = {
  ROLE: 'role',
  PATIENT_CHOIX: 'patient_choix',
  SAISIE_CAS: 'saisie_cas',
  QUESTIONING: 'questioning',
  SUBMITTED: 'submitted',
  RETRIEVE_REPORT: 'retrieve_report',
  PHYSICIAN_SELECT: 'physician_select',
  PHYSICIAN_INPUT: 'physician_input',
  COMPLETED: 'completed',
}

const STEP_LABELS = {
  role: 'Accueil',
  patient_choix: 'Espace patient',
  saisie_cas: 'Description du cas',
  questioning: 'Entretien clinique',
  submitted: 'Dossier soumis',
  retrieve_report: 'Récupération du rapport',
  physician_select: 'Sélection du dossier',
  physician_input: 'Validation médecin',
  completed: 'Terminé',
}

function App() {
  const [messages, setMessages] = useState([])
  const [step, setStep] = useState(STEPS.ROLE)
  const [threadId, setThreadId] = useState(null)
  const [inputValue, setInputValue] = useState('')
  const [loading, setLoading] = useState(false)
  const [questionIndex, setQuestionIndex] = useState(0)
  const [totalQuestions, setTotalQuestions] = useState(0)
  const [pendingList, setPendingList] = useState([])
  const [finalReport, setFinalReport] = useState(null)
  const messagesEndRef = useRef(null)
  const inputRef = useRef(null)

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading])

  useEffect(() => {
    if (!loading) inputRef.current?.focus()
  }, [loading, step])

  function addMessage(role, content) {
    setMessages(prev => [...prev, { role, content }])
  }

  function reset() {
    setMessages([])
    setStep(STEPS.ROLE)
    setThreadId(null)
    setInputValue('')
    setLoading(false)
    setQuestionIndex(0)
    setTotalQuestions(0)
    setPendingList([])
    setFinalReport(null)
  }

  function downloadPdf(reportText, consultationId) {
    const doc = new jsPDF({ unit: 'mm', format: 'a4' })
    const pageW = doc.internal.pageSize.getWidth()
    const pageH = doc.internal.pageSize.getHeight()
    const margin = 20
    const maxW = pageW - margin * 2
    let y = margin

    function checkPage(needed = 8) {
      if (y + needed > pageH - margin) {
        doc.addPage()
        y = margin
      }
    }

    
    doc.setFillColor(79, 185, 191)
    doc.rect(0, 0, pageW, 28, 'F')
    doc.setTextColor(255, 255, 255)
    doc.setFontSize(22)
    doc.setFont('helvetica', 'bold')
    doc.text('AGENTIS', pageW / 2, 13, { align: 'center' })
    doc.setFontSize(10)
    doc.setFont('helvetica', 'normal')
    doc.text('Système multi-agents d\'orientation clinique', pageW / 2, 21, { align: 'center' })

    y = 36

    
    doc.setTextColor(120, 120, 120)
    doc.setFontSize(9)
    doc.text(`Consultation : ${consultationId}`, margin, y)
    doc.text(`Généré le : ${new Date().toLocaleDateString('fr-FR', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' })}`, pageW - margin, y, { align: 'right' })
    y += 5

   
    doc.setDrawColor(220, 220, 220)
    doc.line(margin, y, pageW - margin, y)
    y += 8

    
    doc.setTextColor(30, 30, 30)
    const rawLines = reportText.split('\n')

    for (const raw of rawLines) {
      const line = raw.trim()

      if (!line) {
        y += 4
        continue
      }

      const isSection = /^\d+\.\s+[A-ZÀÉÈÊËÎÏÔÙÛÜ\s]+$/.test(line) || /^[A-ZÀÉÈÊËÎÏÔÙÛÜ\s]{6,}$/.test(line)

      if (isSection) {
        checkPage(12)
        y += 3
        doc.setFillColor(240, 250, 251)
        doc.setDrawColor(79, 185, 191)
        doc.roundedRect(margin, y - 4, maxW, 9, 2, 2, 'FD')
        doc.setFont('helvetica', 'bold')
        doc.setFontSize(10)
        doc.setTextColor(30, 120, 125)
        doc.text(line, margin + 3, y + 2)
        doc.setTextColor(30, 30, 30)
        y += 10
      } else {
        checkPage(7)
        doc.setFont('helvetica', 'normal')
        doc.setFontSize(10)
        const wrapped = doc.splitTextToSize(line, maxW)
        for (const wl of wrapped) {
          checkPage(6)
          doc.text(wl, margin, y)
          y += 6
        }
      }
    }

    const totalPages = doc.internal.getNumberOfPages()
    for (let p = 1; p <= totalPages; p++) {
      doc.setPage(p)
      doc.setDrawColor(220, 220, 220)
      doc.line(margin, pageH - 14, pageW - margin, pageH - 14)
      doc.setFontSize(8)
      doc.setTextColor(160, 160, 160)
      doc.text('Ce rapport ne remplace pas une consultation médicale en personne.', pageW / 2, pageH - 9, { align: 'center' })
      doc.text(`Page ${p} / ${totalPages}`, pageW - margin, pageH - 9, { align: 'right' })
    }

    doc.save(`rapport-agentis-${consultationId.slice(0, 8)}.pdf`)
  }

  async function handleSend() {
    const text = inputValue.trim()
    if (!text || loading) return
    setInputValue('')

    if (step === STEPS.ROLE) {
      addMessage('user', text)
      const lower = text.toLowerCase()
      if (lower.includes('patient') || lower === 'p' || lower === '1') {
        setStep(STEPS.PATIENT_CHOIX)
        addMessage('assistant',
          'Bonjour ! Que souhaitez-vous faire ?\n\n' +
          '**1. Nouvelle consultation** — décrire un nouveau cas médical\n' +
          '**2. Récupérer mon rapport** — entrer mon numéro de consultation'
        )
      } else if (
        lower.includes('médecin') || lower.includes('medecin') ||
        lower.includes('physician') || lower === 'm' || lower === '2'
      ) {
        setStep(STEPS.PHYSICIAN_SELECT)
        addMessage('assistant', 'Connexion médecin... Recherche des dossiers en attente.')
        await loadPendingConsultations()
      } else {
        addMessage('assistant', 'Veuillez choisir votre rôle : tapez **Patient** ou **Médecin**.')
      }
      return
    }

    if (step === STEPS.PATIENT_CHOIX) {
      addMessage('user', text)
      const lower = text.toLowerCase()
      if (lower === '1' || lower.includes('nouvelle') || lower.includes('nouveau') || lower.includes('consultation')) {
        setStep(STEPS.SAISIE_CAS)
        addMessage('assistant',
          'Décrivez votre cas médical en quelques phrases.\n' +
          'Incluez vos symptômes, leur durée, et toute information pertinente.'
        )
      } else if (lower === '2' || lower.includes('rapport') || lower.includes('récupérer') || lower.includes('numero') || lower.includes('numéro')) {
        setStep(STEPS.RETRIEVE_REPORT)
        addMessage('assistant', 'Entrez votre numéro de consultation (l\'identifiant reçu lors de votre précédente visite).')
      } else {
        addMessage('assistant', 'Tapez **1** pour une nouvelle consultation ou **2** pour récupérer votre rapport.')
      }
      return
    }

    if (step === STEPS.SAISIE_CAS) {
      addMessage('user', text)
      setLoading(true)
      try {
        const res = await fetch(`${API}/consultation/start`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ patient_case: text }),
        })
        const data = await res.json()
        setThreadId(data.thread_id)
        setQuestionIndex(data.question_index)
        setTotalQuestions(data.total_questions)
        setStep(STEPS.QUESTIONING)
        addMessage('assistant', data.question)
      } catch {
        addMessage('assistant', 'Erreur de connexion au serveur. Vérifiez que le backend est démarré.')
      } finally {
        setLoading(false)
      }
      return
    }

    if (step === STEPS.QUESTIONING) {
      addMessage('user', text)
      setLoading(true)
      try {
        const res = await fetch(`${API}/consultation/answer`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ thread_id: threadId, answer: text }),
        })
        const data = await res.json()
        if (data.status === 'questioning') {
          setQuestionIndex(data.question_index)
          addMessage('assistant', data.question)
        } else if (data.status === 'awaiting_physician') {
          setStep(STEPS.SUBMITTED)
          addMessage('assistant',
            '**Merci, votre dossier a bien été soumis.**\n\n' +
            'Un médecin va examiner votre cas et établir votre rapport.\n\n' +
            '📋 **Votre numéro de consultation :**\n' +
            `\`${threadId}\`\n\n` +
            'Conservez ce numéro. Une fois votre rapport prêt, revenez et choisissez **"Récupérer mon rapport"** pour le consulter.'
          )
        }
      } catch {
        addMessage('assistant', 'Erreur lors de l\'envoi de votre réponse.')
      } finally {
        setLoading(false)
      }
      return
    }

    if (step === STEPS.RETRIEVE_REPORT) {
      addMessage('user', text)
      setLoading(true)
      try {
        const res = await fetch(`${API}/consultation/${text.trim()}/report`)
        if (res.status === 404) {
          const err = await res.json()
          if (err.detail === 'Session introuvable') {
            addMessage('assistant', 'Numéro de consultation introuvable. Vérifiez l\'identifiant et réessayez.')
          } else {
            addMessage('assistant',
              '⏳ **Votre rapport n\'est pas encore disponible.**\n\n' +
              'Le médecin n\'a pas encore traité votre dossier. Revenez plus tard avec le même numéro.'
            )
          }
        } else {
          const data = await res.json()
          const id = text.trim()
          setThreadId(id)
          setFinalReport(data.final_report)
          setStep(STEPS.COMPLETED)
          addMessage('assistant',
            '✅ **Votre rapport de consultation est prêt.**\n\n' + data.final_report
          )
        }
      } catch {
        addMessage('assistant', 'Erreur lors de la récupération du rapport.')
      } finally {
        setLoading(false)
      }
      return
    }

    if (step === STEPS.PHYSICIAN_SELECT) {
      addMessage('user', text)
      const num = parseInt(text.trim(), 10)
      if (isNaN(num) || num < 1 || num > pendingList.length) {
        addMessage('assistant', `Entrez un numéro entre 1 et ${pendingList.length}.`)
        return
      }
      const selected = pendingList[num - 1]
      setThreadId(selected.thread_id)
      setStep(STEPS.PHYSICIAN_INPUT)
      let detail = `**Dossier n°${num} — Synthèse clinique préliminaire**\n\n`
      if (selected.diagnostic_summary) {
        detail += `**Diagnostic préliminaire :**\n${selected.diagnostic_summary}\n\n`
      }
      if (selected.interim_care) {
        detail += `**Soins immédiats appliqués :**\n${selected.interim_care}\n\n`
      }
      if (!selected.diagnostic_summary && !selected.interim_care) {
        detail += `**Cas décrit par le patient :**\n${selected.patient_case}\n\n`
      }
      detail += 'Entrez votre **plan de traitement** pour valider ce dossier.'
      addMessage('assistant', detail)
      return
    }

    if (step === STEPS.PHYSICIAN_INPUT) {
      addMessage('user', text)
      setLoading(true)
      try {
        const res = await fetch(`${API}/consultation/resume`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ thread_id: threadId, physician_treatment: text }),
        })
        const data = await res.json()
        setFinalReport(data.final_report)
        setStep(STEPS.COMPLETED)
        addMessage('assistant',
          '✅ **Rapport final généré avec succès.**\n\n' + data.final_report + '\n\n' +
          '*Le patient peut maintenant récupérer son rapport avec son numéro de consultation.*'
        )
      } catch {
        addMessage('assistant', 'Erreur lors de la soumission du traitement.')
      } finally {
        setLoading(false)
      }
      return
    }
  }

  async function loadPendingConsultations() {
    setLoading(true)
    try {
      const res = await fetch(`${API}/consultations/pending`)
      const data = await res.json()
      if (data.pending && data.pending.length > 0) {
        setPendingList(data.pending)
        const list = data.pending.map((c, i) => {
          const summary = c.diagnostic_summary
            ? `\n   📋 *${c.diagnostic_summary.slice(0, 150)}${c.diagnostic_summary.length > 150 ? '...' : ''}*`
            : `\n   ${c.patient_case.slice(0, 100)}...`
          return `**${i + 1}.** Dossier patient${summary}`
        }).join('\n\n')
        addMessage('assistant',
          `**${data.count} dossier(s) en attente de validation :**\n\n${list}\n\n` +
          'Tapez le **numéro** du dossier que vous souhaitez traiter.'
        )
        setStep(STEPS.PHYSICIAN_SELECT)
      } else {
        addMessage('assistant', 'Aucun dossier en attente de validation pour le moment.')
        setStep(STEPS.ROLE)
      }
    } catch {
      addMessage('assistant', 'Impossible de charger les dossiers en attente.')
      setStep(STEPS.ROLE)
    } finally {
      setLoading(false)
    }
  }

  function handleKeyDown(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  function renderContent(content) {
    return content
      .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
      .replace(/\*(.*?)\*/g, '<em>$1</em>')
      .replace(/`([^`]+)`/g, '<code>$1</code>')
      .replace(/\n/g, '<br/>')
  }

  function getPlaceholder() {
    switch (step) {
      case STEPS.ROLE:             return 'Tapez Patient ou Médecin...'
      case STEPS.PATIENT_CHOIX:    return 'Tapez 1 (nouvelle consultation) ou 2 (récupérer rapport)...'
      case STEPS.SAISIE_CAS:       return 'Décrivez votre cas médical...'
      case STEPS.QUESTIONING:      return 'Votre réponse...'
      case STEPS.RETRIEVE_REPORT:  return 'Entrez votre numéro de consultation...'
      case STEPS.PHYSICIAN_SELECT: return `Tapez un numéro (1 à ${pendingList.length})...`
      case STEPS.PHYSICIAN_INPUT:  return 'Entrez votre plan de traitement...'
      case STEPS.SUBMITTED:
      case STEPS.COMPLETED:        return 'Cliquez sur ↺ pour recommencer'
      default:                     return 'Message...'
    }
  }

  const isDisabled = loading || step === STEPS.SUBMITTED || step === STEPS.COMPLETED
  const showWelcome = step === STEPS.ROLE && messages.length === 0

  return (
    <div className="app-wrapper">
      <div className="app-top">
        <div className="header-brand">AGENTIS</div>
        <span className="header-dot">·</span>
        <div className="header-subtitle">Système multi-agents d'orientation clinique</div>
      </div>

      <div className="chat-card">
      {/* Header — bouton reset uniquement */}
      <div className="chat-header">
        <span className="header-disclaimer">
          <svg className="disclaimer-icon" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
            <path d="M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z" fill="#f5c518" stroke="#111" strokeWidth="1.2" strokeLinejoin="round"/>
            <line x1="12" y1="9" x2="12" y2="13" stroke="#111" strokeWidth="2" strokeLinecap="round"/>
            <circle cx="12" cy="16.5" r="1" fill="#111"/>
          </svg>
          Ce système ne remplace pas une consultation médicale.
        </span>
        <button className="reset-btn" onClick={reset} title="Réinitialiser">↺</button>
      </div>

      {/* Badges */}
      <div className="badges">
        {step !== STEPS.ROLE && (
          <span className="badge">{STEP_LABELS[step] || step}</span>
        )}
        {threadId && step !== STEPS.SUBMITTED && step !== STEPS.COMPLETED && (
          <span className="badge badge-session">Session : {threadId.slice(0, 8)}...</span>
        )}
        {step === STEPS.QUESTIONING && totalQuestions > 0 && (
          <span className="badge badge-progress">
            Question {questionIndex + 1} / {totalQuestions}
          </span>
        )}
      </div>

      {/* Messages */}
      <div className="messages-area">
        {showWelcome && (
          <div className="welcome">
            <div className="welcome-message">
              <span className="welcome-line1">Bienvenue.</span>
              <span className="welcome-line2">Comment puis-je vous aider aujourd'hui ?</span>
            </div>
            <div className="welcome-actions">
              <div className="action-card" onClick={() => setInputValue('Patient')}>
                <svg className="action-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                  <circle cx="12" cy="8" r="4"/>
                  <path d="M4 20c0-4 3.6-7 8-7s8 3 8 7"/>
                </svg>
                <span className="action-text">Je suis un patient</span>
              </div>
              <div className="action-card" onClick={() => setInputValue('Médecin')}>
                <span className="action-icon-text">⚕</span>
                <span className="action-text">Je suis un médecin</span>
              </div>
            </div>
            <div className="welcome-hint">Ou tapez votre rôle ci-dessous pour commencer</div>
          </div>
        )}

        {messages.map((msg, i) => (
          <div key={i} className={`message-row ${msg.role}`}>
            <div className="message-label">{msg.role === 'assistant' ? 'ASSISTANT' : 'MOI'}</div>
            <div
              className={`bubble ${msg.role}`}
              dangerouslySetInnerHTML={{ __html: renderContent(msg.content) }}
            />
          </div>
        ))}

        {loading && (
          <div className="message-row assistant">
            <div className="message-label">ASSISTANT</div>
            <div className="bubble assistant typing">
              <span className="dot" /><span className="dot" /><span className="dot" />
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Bouton PDF + Input */}
      <div className="bottom-area">
        {finalReport && step === STEPS.COMPLETED && (
          <button
            className="pdf-btn"
            onClick={() => downloadPdf(finalReport, threadId)}
          >
            ⬇ Télécharger le rapport PDF
          </button>
        )}

        <div className="input-area">
          <textarea
            ref={inputRef}
            className="chat-input"
            placeholder={getPlaceholder()}
            value={inputValue}
            onChange={e => setInputValue(e.target.value)}
            onKeyDown={handleKeyDown}
            disabled={isDisabled}
            rows={1}
          />
          <button
            className="send-btn"
            onClick={handleSend}
            disabled={isDisabled || !inputValue.trim()}
          >
            ➤
          </button>
        </div>
      </div>
    </div>
    </div>
  )
}

export default App
