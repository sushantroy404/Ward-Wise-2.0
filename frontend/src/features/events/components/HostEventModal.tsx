import { useEffect, useState, type FormEvent } from 'react';
import { Button, Card, IconButton, Input } from '@/components/common';
import {
  EVENT_CATEGORY_LABELS,
  EVENT_PROVINCES,
  type CreateEventInput,
  type EventCategory,
} from '../types';

export interface HostEventModalProps {
  isOpen: boolean;
  defaultOrganizerName: string;
  onClose: () => void;
  onCreate: (input: CreateEventInput) => Promise<void>;
}

interface FormErrors {
  title?: string;
  description?: string;
  dateIso?: string;
  venue?: string;
  locationLabel?: string;
  organizerName?: string;
}

export function HostEventModal({
  isOpen,
  defaultOrganizerName,
  onClose,
  onCreate,
}: HostEventModalProps) {
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [category, setCategory] = useState<EventCategory>('community');
  const [dateIso, setDateIso] = useState('2026-12-28');
  const [startTime, setStartTime] = useState('9:00 AM');
  const [endTime, setEndTime] = useState('11:30 AM');
  const [venue, setVenue] = useState('');
  const [locationLabel, setLocationLabel] = useState('');
  const [province, setProvince] = useState<string>('Bagmati Province');
  const [organizerName, setOrganizerName] = useState(defaultOrganizerName);
  const [errors, setErrors] = useState<FormErrors>({});
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    if (!isOpen) return;
    const handleEscape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onClose();
    };
    document.addEventListener('keydown', handleEscape);
    return () => document.removeEventListener('keydown', handleEscape);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const validate = (): boolean => {
    const nextErrors: FormErrors = {};
    if (title.trim().length < 4) {
      nextErrors.title = 'Event title must be at least 4 characters.';
    }
    if (description.trim().length < 10) {
      nextErrors.description = 'Description must be at least 10 characters.';
    }
    if (!dateIso.trim()) {
      nextErrors.dateIso = 'Please select an event date.';
    }
    if (!venue.trim()) {
      nextErrors.venue = 'Venue is required.';
    }
    if (!locationLabel.trim()) {
      nextErrors.locationLabel = 'Municipality or district is required.';
    }
    if (!organizerName.trim()) {
      nextErrors.organizerName = 'Organizer name is required.';
    }
    setErrors(nextErrors);
    return Object.keys(nextErrors).length === 0;
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!validate()) return;

    setIsSubmitting(true);
    try {
      await onCreate({
        title: title.trim(),
        description: description.trim(),
        category,
        dateIso,
        startTime: startTime.trim() || '9:00 AM',
        endTime: endTime.trim() || '11:00 AM',
        venue: venue.trim(),
        locationLabel: locationLabel.trim(),
        province,
        organizerName: organizerName.trim(),
      });
      setTitle('');
      setDescription('');
      setVenue('');
      setLocationLabel('');
      setErrors({});
      onClose();
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="host-event-title"
      className="fixed inset-0 z-50 flex items-center justify-center p-md bg-black/45 backdrop-blur-xs"
    >
      <div aria-hidden="true" onClick={onClose} className="fixed inset-0" />

      <Card
        variant="elevated"
        padding="lg"
        className="relative z-10 w-full max-w-[560px] max-h-[90vh] overflow-y-auto subtle-scrollbar flex flex-col gap-md"
      >
        <div className="flex items-start justify-between gap-sm pb-sm border-b border-light-outline dark:border-dark-outline">
          <div>
            <h2
              id="host-event-title"
              className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface"
            >
              Host Event
            </h2>
            <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
              Create a civic meetup, cleanup, or public gathering across Nepal.
            </p>
          </div>
          <IconButton
            icon="close"
            variant="ghost"
            size="sm"
            aria-label="Close host event dialog"
            onClick={onClose}
          />
        </div>

        <div className="p-sm rounded bg-light-primary-container/60 dark:bg-dark-primary-container/60 border border-light-outline dark:border-dark-outline font-body text-body-sm text-light-on-primary-container dark:text-dark-on-primary-container">
          Frontend prototype: hosted events are saved in this browser session only and are not
          published to a backend server.
        </div>

        <form onSubmit={(e) => void handleSubmit(e)} className="flex flex-col gap-md" noValidate>
          <Input
            id="host-event-name"
            label="Event Title"
            shape="rounded"
            value={title}
            onChange={(e) => {
              setTitle(e.target.value);
              if (errors.title) setErrors((prev) => ({ ...prev, title: undefined }));
            }}
            placeholder="e.g. Pokhara Ward 6 Solar Streetlight Walk"
            error={errors.title}
            required
          />

          <div className="flex flex-col gap-xs">
            <label
              htmlFor="host-event-description"
              className="font-label text-label-md text-light-on-surface dark:text-dark-on-surface"
            >
              Description
            </label>
            <textarea
              id="host-event-description"
              rows={3}
              value={description}
              onChange={(e) => {
                setDescription(e.target.value);
                if (errors.description) setErrors((prev) => ({ ...prev, description: undefined }));
              }}
              placeholder="Share agenda, meeting point, and what attendees should bring."
              aria-invalid={errors.description ? 'true' : undefined}
              className="w-full rounded bg-light-surface-hover dark:bg-dark-surface-hover border border-light-outline dark:border-dark-outline p-md font-body text-body-sm text-light-on-surface dark:text-dark-on-surface placeholder:text-light-on-surface-variant dark:placeholder:text-dark-on-surface-variant focus:outline-none focus:ring-2 focus:ring-light-primary dark:focus:ring-dark-primary"
            />
            {errors.description ? (
              <p className="font-body text-body-sm text-alert">{errors.description}</p>
            ) : null}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-md">
            <div className="flex flex-col gap-xs">
              <label
                htmlFor="host-event-category"
                className="font-label text-label-md text-light-on-surface dark:text-dark-on-surface"
              >
                Category
              </label>
              <select
                id="host-event-category"
                value={category}
                onChange={(e) => setCategory(e.target.value as EventCategory)}
                className="h-9 rounded bg-light-surface-hover dark:bg-dark-surface-hover border border-light-outline dark:border-dark-outline px-md font-body text-body-sm text-light-on-surface dark:text-dark-on-surface focus:outline-none focus:ring-2 focus:ring-light-primary dark:focus:ring-dark-primary"
              >
                {(Object.entries(EVENT_CATEGORY_LABELS) as Array<[EventCategory, string]>).map(
                  ([key, label]) => (
                    <option key={key} value={key}>
                      {label}
                    </option>
                  ),
                )}
              </select>
            </div>

            <Input
              id="host-event-date"
              label="Event Date"
              type="date"
              shape="rounded"
              value={dateIso}
              onChange={(e) => {
                setDateIso(e.target.value);
                if (errors.dateIso) setErrors((prev) => ({ ...prev, dateIso: undefined }));
              }}
              error={errors.dateIso}
              required
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-md">
            <Input
              id="host-event-start"
              label="Start Time"
              shape="rounded"
              value={startTime}
              onChange={(e) => setStartTime(e.target.value)}
              placeholder="e.g. 9:00 AM"
            />
            <Input
              id="host-event-end"
              label="End Time"
              shape="rounded"
              value={endTime}
              onChange={(e) => setEndTime(e.target.value)}
              placeholder="e.g. 11:30 AM"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-md">
            <Input
              id="host-event-venue"
              label="Venue"
              shape="rounded"
              value={venue}
              onChange={(e) => {
                setVenue(e.target.value);
                if (errors.venue) setErrors((prev) => ({ ...prev, venue: undefined }));
              }}
              placeholder="e.g. Lakeside Community Hall"
              error={errors.venue}
              required
            />
            <Input
              id="host-event-location"
              label="Municipality / District"
              shape="rounded"
              value={locationLabel}
              onChange={(e) => {
                setLocationLabel(e.target.value);
                if (errors.locationLabel) {
                  setErrors((prev) => ({ ...prev, locationLabel: undefined }));
                }
              }}
              placeholder="e.g. Pokhara, Kaski"
              error={errors.locationLabel}
              required
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-md">
            <div className="flex flex-col gap-xs">
              <label
                htmlFor="host-event-province"
                className="font-label text-label-md text-light-on-surface dark:text-dark-on-surface"
              >
                Province
              </label>
              <select
                id="host-event-province"
                value={province}
                onChange={(e) => setProvince(e.target.value)}
                className="h-9 rounded bg-light-surface-hover dark:bg-dark-surface-hover border border-light-outline dark:border-dark-outline px-md font-body text-body-sm text-light-on-surface dark:text-dark-on-surface focus:outline-none focus:ring-2 focus:ring-light-primary dark:focus:ring-dark-primary"
              >
                {EVENT_PROVINCES.map((prov) => (
                  <option key={prov} value={prov}>
                    {prov}
                  </option>
                ))}
              </select>
            </div>

            <Input
              id="host-event-organizer"
              label="Organizer"
              shape="rounded"
              value={organizerName}
              onChange={(e) => {
                setOrganizerName(e.target.value);
                if (errors.organizerName) {
                  setErrors((prev) => ({ ...prev, organizerName: undefined }));
                }
              }}
              error={errors.organizerName}
              required
            />
          </div>

          <div className="flex items-center justify-end gap-sm pt-sm border-t border-light-outline dark:border-dark-outline">
            <Button type="button" variant="secondary" size="md" onClick={onClose}>
              Cancel
            </Button>
            <Button type="submit" variant="primary" size="md" disabled={isSubmitting}>
              {isSubmitting ? 'Creating...' : 'Publish Session Event'}
            </Button>
          </div>
        </form>
      </Card>
    </div>
  );
}
