from catalog.management.commands.seed_store import Command as SeedStoreCommand


class Command(SeedStoreCommand):
    help = "Alias for seed_store: seeds categories, products (default: 20), placeholder images, and test accounts."
