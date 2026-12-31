import random
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.applications.models import Application
from apps.jobs.models import JobMatch, JobOffer

from . import _demo_data as data

User = get_user_model()

STATUSES = [s.value for s in Application.Status]
DEMO_USERNAME = 'demo'


class Command(BaseCommand):
    help = "Populate the database with demo data (user 'demo', offers, applications, matches)."

    def add_arguments(self, parser):
        parser.add_argument('--offers', type=int, default=15, help='Number of job offers (default: 15).')
        parser.add_argument('--password', default=None, help="Password of the 'demo' user (generated if omitted).")
        parser.add_argument('--seed', type=int, default=42, help='Random seed for reproducible data.')
        parser.add_argument('--reset', action='store_true', help="Delete the demo user's offers first.")
        parser.add_argument('--force', action='store_true', help='Run even when DEBUG is False.')

    def handle(self, *args, **options):
        if not settings.DEBUG and not options['force']:
            raise CommandError('Refusing to seed demo data while DEBUG is False. Use --force to override.')
        if options['offers'] < 1:
            raise CommandError('--offers must be at least 1.')

        rng = random.Random(options['seed'])
        with transaction.atomic():
            user, password = self._get_user(options['password'])
            self._complete_candidate(user)

            if options['reset']:
                JobOffer.objects.filter(user=user).delete()
            if JobOffer.objects.filter(user=user).exists():
                self.stdout.write("Demo offers already exist: nothing created (use --reset to regenerate).")
                offers = applications = matches = 0
            else:
                offers, applications, matches = self._create_offers(user, options['offers'], rng)

        if password:
            self.stdout.write(self.style.WARNING(f"User '{DEMO_USERNAME}' password (shown once): {password}"))
        self.stdout.write(self.style.SUCCESS(
            f'Created {offers} offers, {applications} applications, {matches} matches.'
        ))

    def _get_user(self, password):
        user = User.objects.filter(username=DEMO_USERNAME).first()
        generated = None
        if user is None:
            if password is None:
                password = generated = secrets.token_urlsafe(12)
            user = User(username=DEMO_USERNAME, first_name='Démo', last_name='Candidate', email='demo@example.com')
            user.set_password(password)
            user.save()  # post_save signal creates the Candidate
            user.refresh_from_db()
            return user, generated
        if password is not None:
            user.set_password(password)
            user.save()
        return user, None

    def _complete_candidate(self, user):
        candidate = user.candidate
        for field, value in data.CANDIDATE.items():
            setattr(candidate, field, value)
        candidate.save()

    def _create_offers(self, user, count, rng):
        now = timezone.now()
        templates = data.OFFERS[:]
        rng.shuffle(templates)
        matches = 0
        for i in range(count):
            title, seniority, domain, required, nice, extra = templates[i % len(templates)]
            company = rng.choice(data.COMPANIES)
            location = rng.choice(data.LOCATIONS)
            skills = required + nice
            paragraphs = data.DESCRIPTION_PARAGRAPHS[: rng.randint(1, len(data.DESCRIPTION_PARAGRAPHS))]
            description = '\n\n'.join(
                p.format(team=rng.randint(4, 12), skills=', '.join(skills) or 'à définir') for p in paragraphs
            )
            source = data.SOURCES[i % len(data.SOURCES)]
            offer = JobOffer.objects.create(
                user=user,
                source=source,
                title=title[:100],
                company=company,
                url=f'https://example.com/jobs/{i + 1}',
                raw_description=description,
                location=location,
                remote_policy=rng.choice(data.REMOTE_POLICIES),
                contract_type=rng.choice(data.CONTRACTS),
                required_skills=required,
                nice_to_have_skills=nice,
                extracted_skills=required + nice + extra,
                seniority=seniority,
                business_domain=domain,
                ai_summary=f'Poste de {title[:60]} chez {company} ({location}), secteur {domain}.',
                red_flag=rng.sample(data.RED_FLAGS, rng.randint(0, 2)),
            )

            status = STATUSES[i % len(STATUSES)]
            notes, next_action = data.STATUS_TEXT[status]
            applied_at = None if status == 'SAVED' else now - timedelta(days=rng.randint(7, 30))
            interview_at = None
            if status in ('INTERVIEWED', 'OFFER'):
                interview_at = applied_at + timedelta(days=rng.randint(3, 6))
            Application.objects.create(
                job_offer=offer, status=status, notes=notes, next_action=next_action,
                applied_at=applied_at, interview_at=interview_at,
            )

            if i % 3 != 2:  # about two thirds of offers get a match
                JobMatch.objects.create(
                    job_offer=offer,
                    score=rng.randint(30, 95),
                    strengths=rng.sample(data.STRENGTHS, rng.randint(1, 3)),
                    weaknesses=rng.sample(data.WEAKNESSES, rng.randint(0, 2)),
                    missing_skills=rng.sample(nice, min(len(nice), rng.randint(0, 2))),
                    recommendations=rng.sample(data.RECOMMENDATIONS, rng.randint(1, 3)),
                )
                matches += 1
        return count, count, matches
