// =============================================================================
// Contenu de la landing page PaluScope
// =============================================================================
// TOUT le texte affiché sur la page d'accueil est ici : on peut le modifier sans
// toucher aux composants.
//
// Conventions :
//   - `null` = information pas encore connue. La page affiche alors « À compléter »
//     ou « À venir », clairement marqué, au lieu d'inventer une valeur.
//   - Les images sont servies depuis public/ : un chemin "/dataset/nih_malaria/..."
//     correspond au fichier web/public/dataset/nih_malaria/...
//   - Les métriques in-domain viennent du run de référence run_20261129_135559
//     (artifacts/models/gradient_boosting-20261129_135559/card.json, partition test).
// =============================================================================

export type PhaseStatus = "termine" | "en_cours" | "a_venir";

export interface Phase {
  id: number;
  title: string;
  period: string;
  status: PhaseStatus;
  objective: string;
  methods: string[];
  deliverable: string;
}

export interface DatasetImage {
  src: string;
  /** "parasitee" | "saine" : sert au filtre par classe. */
  label: "parasitee" | "saine";
  alt: string;
}

export interface Dataset {
  id: string;
  name: string;
  source: string;
  url: string | null;
  images: string | null; // nombre d'images, en texte (ex. "27 558")
  smear: string; // type de frottis
  species: string | null;
  classes: string[];
  license: string | null;
  usedSoFar: boolean; // déjà utilisé dans le projet ?
  gallery: DatasetImage[];
}

export interface Metric {
  key: string;
  label: string;
  description: string;
  inDomain: number | null;
  crossDomain: number | null;
}

// ---------------------------------------------------------------------------
// Méta et navigation
// ---------------------------------------------------------------------------
export const site = {
  name: "PaluScope",
  tagline: "Vision par ordinateur au service de la microscopie du paludisme",
  program: "AMA · PIIA Cohorte 2 · Machine Learning",
  repoUrl: "https://github.com/Godwin-AKAKPO/Paluscope_AMA",
  projectPath: "/projet",
  /** Adresse de contact affichée dans le pied de page. Vide = non affichée. */
  contactEmail: "",
  license: "Licence du code : à définir",
  disclaimer:
    "Prototype de recherche et de formation. PaluScope n'est pas un dispositif médical et ne pose aucun diagnostic.",
};

export const nav = [
  { href: "#projet", label: "Projet" },
  { href: "#phases", label: "Phases" },
  { href: "#donnees", label: "Données" },
  { href: "#equipe", label: "Équipe" },
];

// ---------------------------------------------------------------------------
// Hero
// ---------------------------------------------------------------------------
export const hero = {
  eyebrow: "Recherche · Microscopie · Paludisme",
  title: "Voir le paludisme",
  titleAccent: "plus tôt, plus clairement.",
  subtitle:
    "PaluScope aide le microscopiste à repérer les globules rouges parasités sur un frottis sanguin, avec des méthodes que l'on peut expliquer.",
  primaryCta: { label: "Explorer le projet", href: "#projet" },
  secondaryCta: { label: "Voir les données", href: "#donnees" },
  /**
   * Carrousel du hero : une petite histoire en 4 images, composées à partir de vraies
   * cellules du dataset NIH (mêmes cellules, même position d'une image à l'autre).
   * Scène 3 : chromatine détectée par paluscope_core. Scène 4 : les cellules parasitées
   * (étiquettes du dataset) encadrées, pour illustrer ce que PaluScope cherche à faire.
   */
  slides: [
    {
      src: "/images/hero/1-frottis.webp",
      title: "Une goutte de sang",
      text: "Sur un frottis, des milliers de globules rouges. À l'œil nu, le parasite est minuscule.",
      alt: "Champ de globules rouges sur fond clair, comme au microscope.",
    },
    {
      src: "/images/hero/2-parasite.webp",
      title: "Le parasite se cache",
      text: "Plasmodium falciparum vit à l'intérieur du globule rouge. Cerclées : les cellules réellement parasitées.",
      alt: "Le même champ, atténué ; les globules parasités sont entourés d'un cercle carmin.",
    },
    {
      src: "/images/hero/3-chromatine.webp",
      title: "La chromatine le trahit",
      text: "Colorée au Giemsa, l'ADN du parasite forme une tache sombre. PaluScope la repère, pixel par pixel.",
      alt: "Les taches de chromatine détectées apparaissent en jaune dans les globules parasités.",
    },
    {
      src: "/images/hero/4-detection.webp",
      title: "PaluScope signale, l'humain décide",
      text: "L'objectif : signaler les cellules suspectes pour guider le regard. Le microscopiste garde le dernier mot.",
      alt: "Le même champ en couleurs ; des repères carmin encadrent les cellules parasitées.",
    },
  ],
  slidesNote: "Images composées à partir de vraies cellules du dataset NIH.",
  facts: [
    { value: "27 558", label: "cellules analysées" },
    { value: "200", label: "patients" },
    { value: "78", label: "mesures explicables par cellule" },
  ],
};

// ---------------------------------------------------------------------------
// Le problème
// ---------------------------------------------------------------------------
export const problem = {
  eyebrow: "Le problème",
  title: "Une maladie ancienne, un diagnostic qui repose encore sur l'œil humain.",
  paragraphs: [
    "L'Afrique porte l'essentiel du fardeau mondial du paludisme. Le Bénin, comme ses voisins d'Afrique de l'Ouest, vit avec la maladie toute l'année, et les enfants de moins de cinq ans en sont les premières victimes.",
    "L'examen d'un frottis au microscope reste la référence pour confirmer un cas. Mais il se fait champ par champ, à l'œil, par un personnel formé et souvent surchargé. La fatigue et le volume de lames augmentent le risque de passer à côté d'un parasite.",
  ],
  stats: [
    { value: "282 M", label: "cas de paludisme dans le monde en 2024" },
    { value: "610 000", label: "décès dans le monde en 2024" },
    { value: "94 %", label: "des cas surviennent dans la Région africaine de l'OMS" },
    { value: "75 %", label: "des décès de la Région africaine touchent des enfants de moins de 5 ans" },
  ],
  source: {
    label: "Source : OMS, World Malaria Report 2025 (données 2024).",
    url: "https://www.who.int/teams/global-malaria-programme/reports/world-malaria-report-2025",
  },
};

// ---------------------------------------------------------------------------
// Notre approche (pipeline)
// ---------------------------------------------------------------------------
export const approach = {
  eyebrow: "Notre approche",
  title: "Une chaîne lisible, de l'image à la décision.",
  subtitle:
    "Chaque étape a un rôle précis et se vérifie. Aucune boîte noire : on sait toujours sur quoi repose une décision.",
  steps: [
    { key: "image", title: "Image", text: "Un globule rouge photographié au microscope, coloré au Giemsa." },
    { key: "qualite", title: "Qualité", text: "Netteté, contraste, exposition : une image inexploitable n'est jamais classée." },
    { key: "segmentation", title: "Segmentation", text: "On isole la cellule, puis les taches sombres de chromatine du parasite." },
    { key: "features", title: "Features", text: "78 mesures interprétables : forme, couleur, texture, contours, chromatine." },
    { key: "classification", title: "Classification", text: "Six algorithmes comparés ; le meilleur sur la validation devient le champion." },
    { key: "evaluation", title: "Évaluation", text: "Sur des patients jamais vus : sensibilité, spécificité, F1, ROC-AUC." },
  ],
};

// ---------------------------------------------------------------------------
// Les phases (calendrier du cahier des charges)
// ---------------------------------------------------------------------------
export const timeline = {
  eyebrow: "Les phases",
  title: "Six mois, sept étapes.",
  subtitle: "Du 26 septembre 2026 au 27 février 2027, chaque phase livre une brique vérifiable.",
  start: "26 sept. 2026",
  end: "27 févr. 2027",
  phases: [
    {
      id: 0,
      title: "Vision classique",
      period: "Septembre 2026",
      status: "termine",
      objective: "Comprendre l'image numérique et mesurer la qualité technique d'un frottis.",
      methods: ["Histogrammes RGB et HSV", "Seuillage d'Otsu", "Netteté (Laplacien), exposition", "Zones candidates"],
      deliverable: "V0 · Blood Smear Quality Analyzer",
    },
    {
      id: 1,
      title: "Données et features",
      period: "Octobre 2026",
      status: "termine",
      objective: "Transformer des images brutes en un dataset tabulaire, traçable et reproductible.",
      methods: ["Inventaire SHA-256", "Contrôle qualité", "Extraction de features", "Découpage par patient"],
      deliverable: "Dataset de features versionné",
    },
    {
      id: 2,
      title: "ML supervisé",
      period: "Novembre 2026",
      status: "termine",
      objective: "Entraîner et comparer des classifieurs sur des features explicites.",
      methods: ["6 algorithmes classiques", "Validation croisée par patient", "Seuil de Youden", "Importance des features"],
      deliverable: "V1 · Classical Malaria Detector",
    },
    {
      id: 3,
      title: "Non supervisé et robustesse",
      period: "Fin nov. à déc. 2026",
      status: "en_cours",
      objective: "Explorer la structure des données et préparer le changement de domaine.",
      methods: ["Réduction de dimension", "Clustering", "Normalisation des colorations"],
      deliverable: "Analyse de robustesse de domaine",
    },
    {
      id: 4,
      title: "Évaluation scientifique",
      period: "Déc. 2026 à janv. 2027",
      status: "a_venir",
      objective: "Mesurer la performance sur un dataset connu et sur des datasets jamais vus.",
      methods: ["Évaluation in-domain", "Évaluation cross-domain", "Intervalles de confiance"],
      deliverable: "Rapport d'évaluation",
    },
    {
      id: 5,
      title: "Deep learning",
      period: "Janvier 2027",
      status: "a_venir",
      objective: "Comparer l'approche classique à un réseau de neurones.",
      methods: ["CNN", "Transfert d'apprentissage", "Comparaison avec la V1"],
      deliverable: "V2 · Robust Vision Baseline",
    },
    {
      id: 6,
      title: "Productisation",
      period: "Février 2027",
      status: "a_venir",
      objective: "Réunir le travail dans une application de démonstration.",
      methods: ["Application Streamlit", "Documentation", "Démonstration publique"],
      deliverable: "PaluScope Studio V1",
    },
  ] satisfies Phase[],
};

export const statusLabels: Record<PhaseStatus, string> = {
  termine: "Terminé",
  en_cours: "En cours",
  a_venir: "À venir",
};

// ---------------------------------------------------------------------------
// Les données
// ---------------------------------------------------------------------------
const nihGallery = (label: "parasitee" | "saine", prefix: "p" | "s"): DatasetImage[] =>
  Array.from({ length: 16 }, (_, i) => ({
    src: `/dataset/nih_malaria/${label}/${prefix}${String(i + 1).padStart(2, "0")}.webp`,
    label,
    alt:
      label === "parasitee"
        ? "Globule rouge parasité (dataset NIH) : une tache violette de chromatine est visible."
        : "Globule rouge sain (dataset NIH) : coloration homogène, sans tache.",
  }));

export const data = {
  eyebrow: "Les données",
  title: "Des datasets ouverts, documentés, cités.",
  subtitle:
    "PaluScope n'utilise que des données publiques. Chaque image garde sa provenance, et l'évaluation sépare toujours les patients.",
  classLabels: { parasitee: "Parasitée", saine: "Non parasitée" },
  datasets: [
    {
      id: "nih_malaria",
      name: "NIH/NLM Malaria",
      source: "U.S. National Library of Medicine",
      url: "https://lhncbc.nlm.nih.gov/LHC-research/LHC-projects/image-processing/malaria-datasheet.html",
      images: "27 558",
      smear: "Frottis mince",
      species: "P. falciparum",
      classes: ["Parasitée", "Non parasitée"],
      license: "Accès libre (NLM) · à confirmer",
      usedSoFar: true,
      gallery: [...nihGallery("parasitee", "p"), ...nihGallery("saine", "s")],
    },
    {
      id: "uganda_mobile_thick",
      name: "Uganda Mobile Thick",
      source: "Makerere University AI Lab",
      url: null,
      images: null,
      smear: "Goutte épaisse, smartphone",
      species: "P. falciparum",
      classes: ["Parasites", "Leucocytes"],
      license: null,
      usedSoFar: false,
      gallery: [],
    },
    {
      id: "makerere_lacuna_2024",
      name: "Makerere / Lacuna 2024",
      source: "Makerere University · Lacuna Fund",
      url: null,
      images: null,
      smear: "Goutte épaisse",
      species: null,
      classes: ["Trophozoïtes", "Leucocytes", "Négatif"],
      license: null,
      usedSoFar: false,
      gallery: [],
    },
    {
      id: "bbbc041",
      name: "BBBC041",
      source: "Broad Bioimage Benchmark Collection",
      url: "https://bbbc.broadinstitute.org/BBBC041",
      images: "1 364",
      smear: "Frottis mince",
      species: "P. vivax",
      classes: ["Hématies", "Leucocytes", "Stades parasitaires"],
      license: "CC BY-NC-SA 3.0",
      usedSoFar: false,
      gallery: [],
    },
  ] satisfies Dataset[],
};

// ---------------------------------------------------------------------------
// Technologies
// ---------------------------------------------------------------------------
/** `icon` : nom d'export de la librairie simple-icons (null = texte seul). */
export const technologies = {
  eyebrow: "Technologies",
  title: "Des outils ouverts, éprouvés.",
  items: [
    { name: "Python", icon: "siPython" },
    { name: "NumPy", icon: "siNumpy" },
    { name: "pandas", icon: "siPandas" },
    { name: "OpenCV", icon: "siOpencv" },
    { name: "scikit-image", icon: null },
    { name: "scikit-learn", icon: "siScikitlearn" },
    { name: "PyTorch", icon: "siPytorch" },
    { name: "Keras", icon: "siKeras" },
    { name: "Streamlit", icon: "siStreamlit" },
    { name: "Jupyter", icon: "siJupyter" },
    { name: "FastAPI", icon: "siFastapi" },
    { name: "GitHub", icon: "siGithub" },
  ],
};

// ---------------------------------------------------------------------------
// Équipe et programme
// ---------------------------------------------------------------------------
export const team = {
  eyebrow: "Équipe et programme",
  title: "Deux personnes, un programme exigeant.",
  program: {
    name: "AMA · PIIA Cohorte 2",
    track: "Parcours Machine Learning",
    text: "PaluScope est le projet fil rouge du parcours : chaque phase applique une partie du programme à un problème de santé réel.",
  },
  members: [
    {
      name: "Godwin Akakpo",
      initials: "GA",
      github: "https://github.com/Godwin-AKAKPO",
    },
    {
      name: "Bénoit",
      initials: "B",
      github: null,
    },
  ],
};

// ---------------------------------------------------------------------------
// Éthique, CTA final, pied de page
// ---------------------------------------------------------------------------
export const ethics = {
  title: "Un outil de recherche, pas un outil de diagnostic.",
  points: [
    "PaluScope ne pose aucun diagnostic et ne remplace pas la lecture d'un microscopiste.",
    "Une image de mauvaise qualité n'est jamais classée : elle est signalée comme non interprétable.",
    "Les performances valent pour les données testées ; elles devront être confirmées sur d'autres laboratoires.",
    "Aucune donnée de patient identifiable n'est utilisée : uniquement des datasets publics.",
  ],
};

export const finalCta = {
  title: "Entrer dans PaluScope",
  text: "Données, démarche et analyse d'une cellule en direct.",
  label: "Entrer dans PaluScope",
};

export const footer = {
  credits: [
    { name: "NIH/NLM Malaria Dataset", by: "U.S. National Library of Medicine" },
    { name: "BBBC041", by: "Broad Bioimage Benchmark Collection" },
    { name: "Uganda Mobile Thick", by: "Makerere University AI Lab" },
    { name: "Makerere / Lacuna 2024", by: "Makerere University, Lacuna Fund" },
  ],
};
