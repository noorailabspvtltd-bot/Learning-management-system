import { useEffect, useState, type FormEvent } from 'react'
import { Icon } from './Icon'
import { MAX_BATCH_STUDENTS, type Batch, type BatchStatus, type CreateBatchPayload } from '../types/batch'
import { normalizeBatchDates } from '../utils/batchDates'
import { getCourses, type Course } from '../api/courseApi'
import { getBatches } from '../services/batches'

const statusLabels: Record<BatchStatus, string> = {
  PLANNED: 'Planned',
  ONGOING: 'Ongoing',
  COMPLETED: 'Completed',
  CANCELLED: 'Cancelled',
}

const statusOptions: BatchStatus[] = ['PLANNED', 'ONGOING', 'COMPLETED', 'CANCELLED']
const creatableStatuses: BatchStatus[] = ['PLANNED', 'ONGOING']

interface CreateBatchModalProps {
  onClose: () => void
  onSubmit: (payload: CreateBatchPayload) => Promise<void>
  batch?: Batch
}

const initialForm: CreateBatchPayload = {
  name: '',
  batch_code: '',
  start_date: '',
  end_date: '',
  max_students: 30,
  status: 'PLANNED',
  course: null,
  trainer: null,
}

interface TrainerOption {
  id: number
  name: string
}

export function CreateBatchModal({ onClose, onSubmit, batch }: CreateBatchModalProps) {
  const isEditing = Boolean(batch)
  const [form, setForm] = useState<CreateBatchPayload>(() => batch ? {
    name: batch.name,
    batch_code: batch.batch_code,
    start_date: batch.start_date,
    end_date: batch.end_date,
    max_students: batch.max_students,
    status: batch.status,
    course: batch.course,
    trainer: batch.trainer,
  } : initialForm)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [courses, setCourses] = useState<Course[]>([])
  const [trainers, setTrainers] = useState<TrainerOption[]>([])
  const [optionsLoading, setOptionsLoading] = useState(true)
  const [optionsError, setOptionsError] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    Promise.all([getCourses(), getBatches(controller.signal)])
      .then(([loadedCourses, loadedBatches]) => {
        if (controller.signal.aborted) return
        setCourses(loadedCourses)
        const uniqueTrainers = new Map<number, TrainerOption>()
        loadedBatches.forEach((loadedBatch) => {
          if (loadedBatch.trainer != null) {
            uniqueTrainers.set(loadedBatch.trainer, {
              id: loadedBatch.trainer,
              name: loadedBatch.trainer_name || `Trainer ${loadedBatch.trainer}`,
            })
          }
        })
        setTrainers(Array.from(uniqueTrainers.values()))
      })
      .catch((optionError: unknown) => {
        if (!controller.signal.aborted) {
          setOptionsError(optionError instanceof Error ? optionError.message : 'Unable to load courses and trainers.')
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setOptionsLoading(false)
      })
    return () => controller.abort()
  }, [])

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    if (form.course == null) {
      setError('Select a course.')
      return
    }
    if (form.trainer == null) {
      setError('Select a trainer.')
      return
    }
    const dates = normalizeBatchDates(form.start_date, form.end_date)
    if (!dates) {
      setError('Enter valid dates in YYYY-MM-DD format, with the end date on or after the start date.')
      return
    }

    setSubmitting(true)
    try {
      await onSubmit({ ...form, ...dates })
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : 'Unable to create the batch.')
    } finally {
      setSubmitting(false)
    }
  }

  function update<K extends keyof CreateBatchPayload>(key: K, value: CreateBatchPayload[K]) {
    setError('')
    setForm((current) => ({ ...current, [key]: value }))
  }

  return (
    <div className="modal-backdrop" onMouseDown={(event) => {
      if (event.target === event.currentTarget && !submitting) onClose()
    }}>
      <section
        className="modal-card"
        role="dialog"
        aria-modal="true"
        aria-labelledby="batch-form-title"
      >
        <div className="modal-heading">
          <div>
            <span className="eyebrow">BATCH MANAGEMENT</span>
            <h2 id="batch-form-title">{isEditing ? 'Edit batch' : 'Create a new batch'}</h2>
            <p>{isEditing ? 'Update the batch details. Change its status from the batch list.' : 'Set up a learning group and invite students later.'}</p>
          </div>
          <button type="button" className="icon-button modal-close" onClick={onClose} aria-label="Close modal" disabled={submitting}>
            <Icon name="close" size={19} />
          </button>
        </div>

        <form className="batch-form" onSubmit={handleSubmit}>
          <label className="form-field form-field-wide">
            <span>Batch name <em>*</em></span>
            <input
              required
              maxLength={100}
              value={form.name}
              onChange={(event) => update('name', event.target.value)}
              placeholder="e.g. AI Foundations — Spring"
            />
          </label>
          <label className="form-field">
            <span>Batch code <em>*</em></span>
            <input
              required
              maxLength={30}
              value={form.batch_code}
              onChange={(event) => update('batch_code', event.target.value)}
              placeholder="e.g. AIF-2025-01"
            />
          </label>
          <label className="form-field">
            <span>Maximum students (1 to {MAX_BATCH_STUDENTS}) <em>*</em></span>
            <input
              required
              type="number"
              min={1}
              max={MAX_BATCH_STUDENTS}
              value={form.max_students}
              onChange={(event) => update('max_students', Number(event.target.value))}
            />
          </label>
          <label className="form-field">
            <span>Course <em>*</em></span>
            <select
              required
              value={form.course ?? ''}
              disabled={optionsLoading || optionsError !== '' || courses.length === 0}
              onChange={(event) => update('course', event.target.value ? Number(event.target.value) : null)}
            >
              <option value="">
                {optionsLoading ? 'Loading courses…' : courses.length === 0 ? 'No courses available' : 'Select a course'}
              </option>
              {courses.map((course) => (
                <option key={course.id} value={course.id}>{course.title}</option>
              ))}
            </select>
          </label>
          <label className="form-field">
            <span>Trainer <em>*</em></span>
            <select
              required
              value={form.trainer ?? ''}
              disabled={optionsLoading || optionsError !== '' || trainers.length === 0}
              onChange={(event) => update('trainer', event.target.value ? Number(event.target.value) : null)}
            >
              <option value="">
                {optionsLoading ? 'Loading trainers…' : trainers.length === 0 ? 'No trainers available' : 'Select a trainer'}
              </option>
              {trainers.map((trainer) => (
                <option key={trainer.id} value={trainer.id}>{trainer.name}</option>
              ))}
            </select>
          </label>
          <label className="form-field">
            <span>Start date <em>*</em></span>
            <input
              required
              type="date"
              value={form.start_date}
              onChange={(event) => update('start_date', event.currentTarget.value)}
            />
          </label>
          <label className="form-field">
            <span>End date <em>*</em></span>
            <input
              required
              type="date"
              min={form.start_date || undefined}
              value={form.end_date}
              onChange={(event) => update('end_date', event.currentTarget.value)}
            />
          </label>
          <label className="form-field form-field-wide">
            <span>Status</span>
            <select
              value={form.status}
              disabled={isEditing}
              onChange={(event) => {
                const selectedStatus = statusOptions.find(
                  (status) => status === event.currentTarget.value,
                )
                if (selectedStatus) update('status', selectedStatus)
              }}
            >
              {statusOptions.map((value) => (
                <option
                  key={value}
                  value={value}
                  disabled={!isEditing && !creatableStatuses.includes(value)}
                >
                  {statusLabels[value]}
                </option>
              ))}
            </select>
          </label>

          {optionsError && <p className="form-error form-field-wide" role="alert">{optionsError}</p>}
          {error && <p className="form-error form-field-wide" role="alert">{error}</p>}
          <div className="modal-footer form-field-wide">
            <button type="button" className="button button-secondary" onClick={onClose} disabled={submitting}>Cancel</button>
            <button type="submit" className="button button-primary" disabled={submitting}>
              {submitting
                ? isEditing ? 'Saving…' : 'Creating…'
                : isEditing ? 'Save changes' : <><Icon name="plus" size={17} /> Create batch</>}
            </button>
          </div>
        </form>
      </section>
    </div>
  )
}
