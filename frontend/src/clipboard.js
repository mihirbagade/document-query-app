export async function copyText(text) {
  // The clipboard API is missing on plain http, such as a phone opening the dev server.
  if (navigator.clipboard) {
    await navigator.clipboard.writeText(text)
    return
  }

  const field = document.createElement('textarea')
  field.value = text
  field.readOnly = true
  field.style.position = 'fixed'
  field.style.opacity = '0'
  document.body.append(field)
  field.select()
  const copied = document.execCommand('copy')
  field.remove()
  if (!copied) throw new Error('Copying is not allowed in this browser.')
}
