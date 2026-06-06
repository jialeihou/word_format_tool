export const STYLE_ORDER = ["title", "body", "heading1", "heading2", "heading3", "heading4", "latin", "page_number"];

export function flattenStyleRows(settings) {
  const styles = settings?.styles ?? {};
  return STYLE_ORDER.filter((key) => styles[key]).map((key) => ({
    key,
    ...styles[key],
  }));
}

export function updateStyle(settings, key, field, value) {
  return {
    ...settings,
    styles: {
      ...settings.styles,
      [key]: {
        ...settings.styles[key],
        [field]: field.endsWith("_pt") ? Number(value) : value,
      },
    },
  };
}

export function updateMargin(settings, key, value) {
  return {
    ...settings,
    margins_cm: {
      ...settings.margins_cm,
      [key]: Number(value),
    },
  };
}

export function updateParagraph(settings, key, value) {
  return {
    ...settings,
    paragraph: {
      ...settings.paragraph,
      [key]: Number(value),
    },
  };
}
