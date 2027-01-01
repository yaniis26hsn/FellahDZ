import Alert from './Alert'

const INPUT_CLASS =
  'w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm text-stone-900 shadow-sm outline-none transition placeholder:text-stone-400 focus:border-emerald-500 focus:ring-2 focus:ring-emerald-500/20'
const LABEL_CLASS = 'block text-sm font-medium text-stone-700'
const HINT_CLASS = 'mt-1 text-xs text-stone-500'

const CATEGORY_OPTIONS = [
  { value: 'fruits', label: 'Fruits' },
  { value: 'legumes', label: 'Légumes' },
  { value: 'autres', label: 'Autres' },
]

/**
 * Presentational product form shared by creation and edition.
 * All state and API calls live in ProducerDashboard.
 */
export default function ProductForm({
  form,
  editing,
  saving,
  error,
  success,
  onChange,
  onSubmit,
  onCancel,
  nameInputRef,
}) {
  const isUnit = form.unit_type === 'unite'
  const quantityStep = isUnit ? '1' : '0.001'

  return (
    <form onSubmit={onSubmit} className="space-y-4">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-stone-900">
            {editing ? 'Modifier le produit' : 'Ajouter un produit'}
          </h2>
          <p className="mt-1 text-sm text-stone-600">
            {editing
              ? 'Mettez à jour les informations puis enregistrez.'
              : 'Publiez un nouveau produit dans votre catalogue.'}
          </p>
        </div>
        {editing && (
          <span className="shrink-0 rounded-full bg-amber-100 px-2.5 py-1 text-xs font-semibold text-amber-800">
            Édition
          </span>
        )}
      </div>

      {error && <Alert type="error">{error}</Alert>}
      {success && <Alert type="success">{success}</Alert>}

      <div>
        <label htmlFor="product-name" className={LABEL_CLASS}>
          Nom du produit <span aria-hidden="true">*</span>
        </label>
        <input
          ref={nameInputRef}
          id="product-name"
          name="name"
          type="text"
          value={form.name}
          onChange={onChange}
          required
          minLength={2}
          maxLength={160}
          placeholder="Ex. Tomates de campagne"
          className={`${INPUT_CLASS} mt-1`}
        />
      </div>

      <div>
        <label htmlFor="product-description" className={LABEL_CLASS}>
          Description
        </label>
        <textarea
          id="product-description"
          name="description"
          value={form.description}
          onChange={onChange}
          rows={3}
          maxLength={1000}
          placeholder="Origine, conditionnement, conseils de conservation…"
          className={`${INPUT_CLASS} mt-1 resize-y`}
        />
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor="product-category" className={LABEL_CLASS}>
            Catégorie <span aria-hidden="true">*</span>
          </label>
          <select
            id="product-category"
            name="category"
            value={form.category}
            onChange={onChange}
            required
            className={`${INPUT_CLASS} mt-1`}
          >
            {CATEGORY_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label htmlFor="product-unit-type" className={LABEL_CLASS}>
            Type de vente <span aria-hidden="true">*</span>
          </label>
          <select
            id="product-unit-type"
            name="unit_type"
            value={form.unit_type}
            onChange={onChange}
            required
            className={`${INPUT_CLASS} mt-1`}
          >
            <option value="unite">À l&apos;unité (quantité entière)</option>
            <option value="poids">Au poids (kg, décimal)</option>
          </select>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor="product-price" className={LABEL_CLASS}>
            Prix unitaire (DA) <span aria-hidden="true">*</span>
          </label>
          <input
            id="product-price"
            name="price_per_unit"
            type="number"
            inputMode="decimal"
            value={form.price_per_unit}
            onChange={onChange}
            required
            min="0.01"
            step="0.01"
            placeholder="Ex. 140.00"
            className={`${INPUT_CLASS} mt-1`}
          />
        </div>

        <div>
          <label htmlFor="product-stock" className={LABEL_CLASS}>
            Stock <span aria-hidden="true">*</span>
          </label>
          <input
            id="product-stock"
            name="stock"
            type="number"
            inputMode="decimal"
            value={form.stock}
            onChange={onChange}
            required
            min="0"
            step={quantityStep}
            placeholder={isUnit ? 'Ex. 24' : 'Ex. 60.5'}
            className={`${INPUT_CLASS} mt-1`}
          />
          <p className={HINT_CLASS}>
            {isUnit ? 'Quantité entière en unités (ex. 24).' : 'Quantité décimale en kg (ex. 1.5).'}
          </p>
        </div>
      </div>

      <div>
        <label htmlFor="product-threshold" className={LABEL_CLASS}>
          Seuil anti-gaspi
        </label>
        <input
          id="product-threshold"
          name="waste_threshold"
          type="number"
          inputMode="decimal"
          value={form.waste_threshold}
          onChange={onChange}
          required
          min="0"
          step={quantityStep}
          placeholder="Ex. 10"
          className={`${INPUT_CLASS} mt-1`}
        />
        <p className={HINT_CLASS}>
          Seuil de stock utilisé par la règle anti-gaspi (même unité que le stock).
        </p>
      </div>

      <label
        htmlFor="product-fresh"
        className="flex cursor-pointer items-start gap-2.5 rounded-lg border border-stone-200 bg-stone-50 px-3 py-2.5"
      >
        <input
          id="product-fresh"
          name="is_fresh"
          type="checkbox"
          checked={form.is_fresh}
          onChange={onChange}
          className="mt-0.5 h-4 w-4 rounded border-stone-300 accent-emerald-600"
        />
        <span>
          <span className="block text-sm font-medium text-stone-800">Produit frais</span>
          <span className="block text-xs text-stone-500">
            Cochez pour un produit périssable : la date de récolte est alors prise en compte.
          </span>
        </span>
      </label>

      {form.is_fresh && (
        <div>
          <label htmlFor="product-harvest" className={LABEL_CLASS}>
            Date et heure de récolte
          </label>
          <input
            id="product-harvest"
            name="harvest_date"
            type="datetime-local"
            value={form.harvest_date}
            onChange={onChange}
            className={`${INPUT_CLASS} mt-1`}
          />
          <p className={HINT_CLASS}>
            Facultatif — utilisée pour la règle anti-gaspi (récolte de plus de 48 h).
          </p>
        </div>
      )}

      <div className="flex flex-wrap items-center gap-3 pt-1">
        <button
          type="submit"
          disabled={saving}
          className="inline-flex items-center justify-center gap-2 rounded-lg bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-emerald-700 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {saving && (
            <span
              className="h-4 w-4 animate-spin rounded-full border-2 border-white/40 border-t-white"
              aria-hidden="true"
            />
          )}
          {saving
            ? 'Enregistrement…'
            : editing
              ? 'Enregistrer les modifications'
              : 'Ajouter le produit'}
        </button>
        {editing && (
          <button
            type="button"
            onClick={onCancel}
            disabled={saving}
            className="rounded-lg border border-stone-300 bg-white px-4 py-2.5 text-sm font-medium text-stone-700 transition hover:bg-stone-50 disabled:cursor-not-allowed disabled:opacity-60"
          >
            Annuler
          </button>
        )}
      </div>
    </form>
  )
}
