import { JobOffer } from '../models/job.model';

export function makeJobOffer(overrides: Partial<JobOffer> = {}): JobOffer {
  return {
    id: 10,
    source: 'hellowork',
    title: 'Dev Angular',
    company: 'ACME',
    description: '',
    url: 'https://www.hellowork.com/fr-fr/emplois/10.html',
    raw_description: 'Description brute',
    location: 'Paris',
    remote_policy: '',
    contract_type: 'CDI',
    required_skills: ['Angular'],
    nice_to_have_skills: ['RxJS'],
    extracted_skills: [],
    seniority: '',
    business_domain: '',
    ai_summary: 'Résumé de test',
    red_flag: [],
    created_at: '',
    updated_at: '',
    ...overrides,
  } as unknown as JobOffer;
}
