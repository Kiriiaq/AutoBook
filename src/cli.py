#!/usr/bin/env python3
"""Interface en ligne de commande pour Album Maker."""

import json
import logging
from pathlib import Path

import click

from src.config.settings import Settings
from src.core.models import Trip
from src.core.pdf_generator import PDFGenerator


@click.command()
@click.option(
    "--input",
    type=click.Path(exists=True, file_okay=False, dir_okay=True, path_type=Path),
    help="Dossier contenant les données Polarsteps",
    required=True,
)
@click.option(
    "--output",
    type=click.Path(dir_okay=False, path_type=Path),
    help="Chemin du fichier PDF de sortie",
    required=True,
)
@click.option(
    "--landscape/--portrait",
    default=True,
    help="Mode paysage (défaut) ou portrait",
)
@click.option(
    "--no-cover",
    is_flag=True,
    help="Ne pas inclure de page de couverture",
)
@click.option(
    "--skip-missing-photos/--error-on-missing",
    default=True,
    help="Ignorer les photos manquantes (défaut)",
)
@click.option(
    "--verbose",
    is_flag=True,
    help="Afficher plus de détails",
)
def main(input, output, landscape, no_cover, skip_missing_photos, verbose):
    """Génère un livre photo PDF à partir de données Polarsteps."""

    logging.basicConfig(
        level=logging.INFO if verbose else logging.WARNING, format="%(message)s"
    )
    logger = logging.getLogger(__name__)

    trip_file = input / "trip.json"
    if not trip_file.exists():
        raise click.ClickException(f"❌ Fichier trip.json non trouvé dans {input}")

    logger.info(f"📂 Chargement des données depuis: {input}")

    with open(trip_file, "r", encoding="utf-8") as f:
        trip_data = json.load(f)

    trip = Trip.from_json(trip_data, input_folder=input)
    logger.info(f"✅ Voyage chargé: {trip.name}")
    logger.info(
        f"📅 Dates: {trip.start_date.strftime('%d/%m/%Y')} - {trip.end_date.strftime('%d/%m/%Y')}"
    )
    logger.info(f"📍 Étapes: {len(trip.steps)}")

    logger.info(f"🎨 Génération du PDF...")

    pdf = PDFGenerator(
        str(output),
        landscape_mode=landscape,
        include_cover=not no_cover,
        skip_missing_photos=skip_missing_photos,
        input_folder=str(input),
    )

    pdf.generate_pdf(trip)

    logger.info(f"✅ PDF généré avec succès: {output}")
    click.echo(f"\n✨ Votre album est prêt: {output}")


if __name__ == "__main__":
    main()
