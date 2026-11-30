from datetime import date, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import Organization, User
from challenges.models import (
    Category,
    Challenge,
    ChallengeBookmark,
    ChallengeVote,
    DiscussionComment,
    FundingPledge,
    Milestone,
    Partnership,
    SolutionProposal,
    SolutionVote,
)


class Command(BaseCommand):
    help = 'Populate CivicBridge with realistic societal challenges, universities, industry partners, and collaborations.'

    @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write('Seeding CivicBridge data...')

        # 1. Categories
        category_specs = [
            ('Clean Water & Sanitation', 'droplet', 'sky', 'Safe drinking water, rural filtration, and wastewater recovery.'),
            ('Renewable Energy', 'sun', 'amber', 'Decentralized solar microgrids, clean cooking, and energy storage.'),
            ('Sustainable Agriculture', 'leaf', 'emerald', 'Cold-chain preservation, precision irrigation, and soil health.'),
            ('Healthcare Access', 'heart', 'rose', 'Rural diagnostics, telemedicine, and affordable medical devices.'),
            ('Urban Mobility', 'truck', 'indigo', 'Accessible transit, last-mile routing, and low-emission logistics.'),
            ('Circular Economy', 'recycle', 'teal', 'Agri-waste valorization, plastic recovery, and green materials.'),
        ]
        categories = {}
        for name, icon, color, desc in category_specs:
            cat, _ = Category.objects.get_or_create(
                name=name,
                defaults={'icon': icon, 'color': color, 'description': desc},
            )
            categories[name] = cat

        # 2. Organizations (Universities, Industry, Civic)
        org_specs = [
            {
                'name': 'IIT Civic Systems Lab',
                'org_type': Organization.OrgType.UNIVERSITY,
                'sector': 'Water & Environmental Engineering',
                'location': 'Chennai, India',
                'website': 'https://example.edu/civic-lab',
                'focus_areas': 'Membrane Filtration, IoT Water Sensors, Rural Sanitation',
                'description': 'Interdisciplinary university research group developing low-cost hardware for public infrastructure.',
            },
            {
                'name': 'National Institute of Clean Energy',
                'org_type': Organization.OrgType.UNIVERSITY,
                'sector': 'Power Systems & Microgrids',
                'location': 'Pune, India',
                'website': 'https://example.edu/nice-energy',
                'focus_areas': 'DC Microgrids, Battery Management, Solar Cold Storage',
                'description': 'University R&D center specializing in resilient off-grid energy architectures.',
            },
            {
                'name': 'Polytechnic Urban Mobility Studio',
                'org_type': Organization.OrgType.UNIVERSITY,
                'sector': 'Smart Transit & Accessibility',
                'location': 'Bengaluru, India',
                'website': 'https://example.edu/mobility-studio',
                'focus_areas': 'GTFS Routing, Accessible UI, EV Fleet Optimization',
                'description': 'Graduate engineering studio partnering with cities to solve transit bottlenecks.',
            },
            {
                'name': 'AquaPure Industries',
                'org_type': Organization.OrgType.INDUSTRY,
                'sector': 'Water Treatment Manufacturing',
                'location': 'Hyderabad, India',
                'website': 'https://example.com/aquapure',
                'focus_areas': 'Modular Filtration, Field Maintenance, CSR Grants',
                'description': 'Industrial water engineering company scaling university-validated filtration units.',
            },
            {
                'name': 'AeroGrid CleanTech',
                'org_type': Organization.OrgType.INDUSTRY,
                'sector': 'Renewable Hardware & IoT',
                'location': 'Pune, India',
                'website': 'https://example.com/aerogrid',
                'focus_areas': 'Smart Inverters, Cold-Chain Telemetry, Field Pilots',
                'description': 'CleanTech hardware partner co-funding rural energy and agricultural cold-chain pilots.',
            },
            {
                'name': 'LogiChain BioSystems',
                'org_type': Organization.OrgType.INDUSTRY,
                'sector': 'Biopolymers & Sustainable Packaging',
                'location': 'Ahmedabad, India',
                'website': 'https://example.com/logichain',
                'focus_areas': 'Agri-Waste Molding, Biodegradable Films, Supply Chains',
                'description': 'Industrial packaging manufacturer converting agricultural residue into commercial goods.',
            },
            {
                'name': 'GramSwasthya Civic Trust',
                'org_type': Organization.OrgType.CIVIC,
                'sector': 'Rural Schools & Public Health',
                'location': 'Jaipur, India',
                'website': 'https://example.org/gramswasthya',
                'focus_areas': 'School Water Safety, Primary Clinics, Community Pilots',
                'description': 'Grassroots NGO connecting rural districts with technical universities and industry CSR.',
            },
        ]
        orgs = {}
        for spec in org_specs:
            org, _ = Organization.objects.get_or_create(
                name=spec['name'],
                defaults=spec,
            )
            orgs[spec['name']] = org

        # 3. Users
        user_specs = [
            {
                'username': 'ananya_civic',
                'first_name': 'Ananya',
                'last_name': 'Deshmukh',
                'email': 'ananya@civicbridge.org',
                'role': User.Role.CITIZEN,
                'organization': orgs['GramSwasthya Civic Trust'],
                'title': 'Community Program Coordinator',
                'location': 'Jaipur, India',
                'expertise_tags': 'Rural Outreach, Public Health, School Infrastructure',
                'is_verified': True,
            },
            {
                'username': 'dr_mehta_lab',
                'first_name': 'Arvind',
                'last_name': 'Mehta',
                'email': 'mehta@iitciviclab.edu',
                'role': User.Role.UNIVERSITY,
                'organization': orgs['IIT Civic Systems Lab'],
                'title': 'Associate Professor, Environmental Systems',
                'location': 'Chennai, India',
                'expertise_tags': 'Adsorption Media, Water Chemistry, Field Sensors',
                'is_verified': True,
            },
            {
                'username': 'prof_kapoor',
                'first_name': 'Neha',
                'last_name': 'Kapoor',
                'email': 'nkapoor@nice-energy.edu',
                'role': User.Role.UNIVERSITY,
                'organization': orgs['National Institute of Clean Energy'],
                'title': 'Principal Investigator, Microgrids',
                'location': 'Pune, India',
                'expertise_tags': 'Thermal Storage, DC Microgrids, Power Electronics',
                'is_verified': True,
            },
            {
                'username': 'rohan_aerogrid',
                'first_name': 'Rohan',
                'last_name': 'Kulkarni',
                'email': 'rohan@aerogrid.com',
                'role': User.Role.INDUSTRY,
                'organization': orgs['AeroGrid CleanTech'],
                'title': 'Director of Open Innovation & Pilots',
                'location': 'Pune, India',
                'expertise_tags': 'IoT Telemetry, Hardware Scale-up, Pilot Grants',
                'is_verified': True,
            },
            {
                'username': 'maya_aquapure',
                'first_name': 'Maya',
                'last_name': 'Nair',
                'email': 'maya@aquapure.com',
                'role': User.Role.INDUSTRY,
                'organization': orgs['AquaPure Industries'],
                'title': 'VP Engineering & CSR Partnerships',
                'location': 'Hyderabad, India',
                'expertise_tags': 'Membrane Manufacturing, Quality Testing, Water Deployment',
                'is_verified': True,
            },
        ]
        users = {}
        for spec in user_specs:
            user, created = User.objects.get_or_create(
                username=spec['username'],
                defaults=spec,
            )
            # Keep showcase contributor profiles non-login (unusable password)
            user.set_unusable_password()
            user.save(update_fields=['password'])
            users[spec['username']] = user

        # Remove legacy demo admin if present
        User.objects.filter(username='admin_civic').delete()

        admin_user, _ = User.objects.get_or_create(
            username='Admin',
            defaults={
                'first_name': 'Platform',
                'last_name': 'Admin',
                'email': 'admin@civicbridge.org',
                'role': User.Role.ADMIN,
                'is_staff': True,
                'is_superuser': True,
                'is_verified': True,
            },
        )
        admin_user.role = User.Role.ADMIN
        admin_user.is_staff = True
        admin_user.is_superuser = True
        admin_user.is_verified = True
        admin_user.set_password('Admin@123')
        admin_user.save()

        # 4. Challenges
        challenge_specs = [
            {
                'title': 'Low-Cost Arsenic & Fluoride Filtration for Rural Government Schools',
                'category': categories['Clean Water & Sanitation'],
                'author': users['ananya_civic'],
                'location': 'Barmer & Nagaur Districts, Rajasthan',
                'target_beneficiaries': '42,000 rural school students across 140 schools',
                'urgency': Challenge.Urgency.CRITICAL,
                'status': Challenge.Status.PILOTING,
                'funding_goal': Decimal('65000.00'),
                'funding_pledged': Decimal('48000.00'),
                'tags': 'Clean Water, Rural Schools, Filtration, IoT Monitoring',
                'is_featured': True,
                'summary': 'Groundwater across 140 rural schools exceeds safe arsenic and fluoride thresholds, while existing RO systems fail due to high maintenance and power cuts.',
                'problem_statement': (
                    'Over 140 primary schools rely on borewell water with 2-4x WHO limits for fluoride and trace arsenic. '
                    'Conventional reverse osmosis plants waste up to 60% of scarce water and break down within months due to membrane fouling and lack of local technicians.\n\n'
                    'We need a gravity-fed or low-power modular filtration unit that local school staff can regenerate safely and monitor remotely.'
                ),
                'impact_metrics': (
                    '- Reduce fluoride below 1.0 mg/L and arsenic below 10 ppb consistently.\n'
                    '- Cut water wastage below 10% compared to conventional RO.\n'
                    '- Achieve operating cost under $0.002 per liter.'
                ),
            },
            {
                'title': 'Solar-Powered Cold-Chain Pods for Smallholder Vegetable Growers',
                'category': categories['Sustainable Agriculture'],
                'author': users['ananya_civic'],
                'location': 'Nashik & Ahmednagar, Maharashtra',
                'target_beneficiaries': '8,500 smallholder horticulture farmers',
                'urgency': Challenge.Urgency.HIGH,
                'status': Challenge.Status.MATCHED,
                'funding_goal': Decimal('80000.00'),
                'funding_pledged': Decimal('55000.00'),
                'tags': 'Cold Chain, Solar, Post-Harvest Loss, Agriculture',
                'is_featured': True,
                'summary': 'Up to 35% of perishable tomatoes and leafy greens spoil before reaching mandi markets due to lack of farm-gate pre-cooling.',
                'problem_statement': (
                    'Smallholder farmers harvest produce in 38°C ambient heat without access to refrigerated transport or reliable grid electricity. '
                    'Diesel-powered cold rooms are unaffordable for village cooperatives.\n\n'
                    'Seeking a modular 2-ton solar + phase-change thermal storage pod with low-cost humidity/temperature telemetry.'
                ),
                'impact_metrics': (
                    '- Reduce post-harvest spoilage from 35% to under 10%.\n'
                    '- Increase farmer net revenue per harvest cycle by 22-30%.\n'
                    '- Zero diesel dependency during 18-hour backup window.'
                ),
            },
            {
                'title': 'Modular DC Solar Microgrids for Off-Grid Maternal Health Clinics',
                'category': categories['Renewable Energy'],
                'author': users['prof_kapoor'],
                'location': 'Koraput & Rayagada, Odisha',
                'target_beneficiaries': '28 rural primary health centers (120,000 residents)',
                'urgency': Challenge.Urgency.CRITICAL,
                'status': Challenge.Status.IN_REVIEW,
                'funding_goal': Decimal('95000.00'),
                'funding_pledged': Decimal('30000.00'),
                'tags': 'Healthcare Energy, DC Microgrid, Vaccine Cold Chain, Solar',
                'is_featured': True,
                'summary': 'Nighttime power blackouts disrupt vaccine refrigerators, fetal monitors, and delivery-room lighting in remote tribal clinics.',
                'problem_statement': (
                    'Primary health clinics in hilly regions face 8-12 hour daily grid outages. Lead-acid inverter setups degrade rapidly in high heat '
                    'and cannot sustain critical medical loads simultaneously.\n\n'
                    'Looking for ruggedized lithium-iron-phosphate microgrid kits paired with predictive fault telemetry and standardized medical DC loads.'
                ),
                'impact_metrics': (
                    '- 99.8% power uptime for vaccine refrigeration and maternity wards.\n'
                    '- 40% lower lifecycle maintenance cost over 5 years.'
                ),
            },
            {
                'title': 'Converting Rice-Husk Agricultural Residue into Biodegradable Food Containers',
                'category': categories['Circular Economy'],
                'author': users['ananya_civic'],
                'location': 'Ludhiana & Patiala Belt, Punjab',
                'target_beneficiaries': '4,200 farming households & urban food ecosystems',
                'urgency': Challenge.Urgency.HIGH,
                'status': Challenge.Status.OPEN,
                'funding_goal': Decimal('50000.00'),
                'funding_pledged': Decimal('15000.00'),
                'tags': 'Circular Economy, Rice Husk, Biodegradable, Clean Air',
                'is_featured': False,
                'summary': 'Seasonal stubble burning degrades regional air quality; decentralized thermo-molding units could turn rice husk into commercial eco-packaging.',
                'problem_statement': (
                    'Farmers face tight 15-day windows between paddy harvest and wheat sowing, leading to widespread residue burning. '
                    'Centralized processing plants suffer from high biomass transport costs.\n\n'
                    'We need compact, village-cluster pulp & thermo-pressing tooling and binder chemistry that matches food-grade oil/moisture resistance.'
                ),
                'impact_metrics': (
                    '- Divert 12,000 tons of paddy residue per season from open burning.\n'
                    '- Produce compostable tableware within 15% cost parity of single-use plastic.'
                ),
            },
            {
                'title': 'Accessible Last-Mile Para-Transit Routing for Elderly & Wheelchair Commuters',
                'category': categories['Urban Mobility'],
                'author': users['dr_mehta_lab'],
                'location': 'Bengaluru Metro Feeder Zones',
                'target_beneficiaries': '65,000 elderly & mobility-impaired urban commuters',
                'urgency': Challenge.Urgency.MEDIUM,
                'status': Challenge.Status.OPEN,
                'funding_goal': Decimal('35000.00'),
                'funding_pledged': Decimal('10000.00'),
                'tags': 'Accessibility, Urban Transit, Civic Tech, EV Shuttles',
                'is_featured': False,
                'summary': 'Metro stations lack reliable barrier-free last-mile connectivity, leaving seniors and wheelchair users stranded in high-traffic corridors.',
                'problem_statement': (
                    'While metro rail stations have elevators, the 1-3 km feeder segment has uneven sidewalks and unscheduled auto-rickshaws. '
                    'Mainstream ride-hailing apps do not track wheelchair-accessible vehicles or voice-first booking.\n\n'
                    'Seeking an open dispatch routing algorithm + lightweight low-floor EV shuttle integration pilot.'
                ),
                'impact_metrics': (
                    '- Under 8-minute average pickup wait time within 2 km metro radius.\n'
                    '- WCAG AAA voice & screen-reader compliant booking interface.'
                ),
            },
            {
                'title': 'Low-Cost AI Otoscope & Tele-Audiology Screening for Rural Primary Care',
                'category': categories['Healthcare Access'],
                'author': users['ananya_civic'],
                'location': 'Gadchiroli & Chandrapur, Maharashtra',
                'target_beneficiaries': '90,000 school-age children & rural patients',
                'urgency': Challenge.Urgency.HIGH,
                'status': Challenge.Status.IN_PROGRESS,
                'funding_goal': Decimal('60000.00'),
                'funding_pledged': Decimal('42000.00'),
                'tags': 'MedTech, Edge AI, Rural Diagnostics, Telemedicine',
                'is_featured': False,
                'summary': 'Untreated middle-ear infections cause preventable childhood hearing loss because ENT specialists are hours away.',
                'problem_statement': (
                    'Community health workers lack affordable diagnostic tools to differentiate viral vs. bacterial ear infections in the field. '
                    'Smartphone-coupled digital otoscopes with offline AI triage can enable early antibiotic or specialist referrals.'
                ),
                'impact_metrics': (
                    '- 90%+ sensitivity on offline otitis media screening.\n'
                    '- Hardware BOM under $45 per health worker kit.'
                ),
            },
        ]

        challenges = {}
        for spec in challenge_specs:
            c, _ = Challenge.objects.get_or_create(title=spec['title'], defaults=spec)
            challenges[spec['title']] = c

        # Seed Votes on Challenges
        all_users = list(users.values())
        for idx, c in enumerate(challenges.values()):
            for u in all_users[: max(2, len(all_users) - (idx % 3))]:
                ChallengeVote.objects.get_or_create(challenge=c, user=u)

        # 5. Solution Proposals
        sol_water, _ = SolutionProposal.objects.get_or_create(
            challenge=challenges['Low-Cost Arsenic & Fluoride Filtration for Rural Government Schools'],
            title='Bio-Char Activated Alumina Gravity Filter + LoRa TDS Node',
            defaults={
                'author': users['dr_mehta_lab'],
                'organization': orgs['IIT Civic Systems Lab'],
                'approach_summary': 'Dual-stage gravity column pairing locally sourced bone-char/activated alumina composite with solar-powered inline conductivity & flow telemetry.',
                'methodology': (
                    '1. Lab column breakthrough curve testing at 15 L/min.\n'
                    '2. Cartridge regeneration protocol using safe dilute alum wash.\n'
                    '3. Low-power LoRaWAN alert node notifying district technicians before media saturation.'
                ),
                'expected_timeline': '16 weeks (Lab validation + 10-school pilot)',
                'estimated_budget': Decimal('42000.00'),
                'trl_level': 6,
                'status': SolutionProposal.Status.IMPLEMENTING,
            },
        )

        sol_cold, _ = SolutionProposal.objects.get_or_create(
            challenge=challenges['Solar-Powered Cold-Chain Pods for Smallholder Vegetable Growers'],
            title='Phase-Change Thermal Battery (PCM) 2-Ton Solar Cold Pod',
            defaults={
                'author': users['prof_kapoor'],
                'organization': orgs['National Institute of Clean Energy'],
                'approach_summary': 'Replaces chemical lithium batteries with food-safe salt-hydrate Phase-Change Material plates charged directly by 3.5 kW rooftop solar PV.',
                'methodology': (
                    '1. Direct-drive DC compressor running during peak solar hours.\n'
                    '2. PCM thermal bank maintains 4°C-7°C for 22 hours overnight.\n'
                    '3. GSM telemetry dashboard tracking door-open events and spoilage risk.'
                ),
                'expected_timeline': '12 weeks (Thermal chamber test + 2 cooperative sites)',
                'estimated_budget': Decimal('52000.00'),
                'trl_level': 7,
                'status': SolutionProposal.Status.SELECTED,
            },
        )

        sol_microgrid, _ = SolutionProposal.objects.get_or_create(
            challenge=challenges['Modular DC Solar Microgrids for Off-Grid Maternal Health Clinics'],
            title='48V Plug-and-Play LiFePO4 Clinic Microgrid with Edge Diagnostics',
            defaults={
                'author': users['prof_kapoor'],
                'organization': orgs['National Institute of Clean Energy'],
                'approach_summary': 'Hot-swappable 5 kWh LiFePO4 modules wired to high-efficiency 48V DC medical vaccine fridges and LED surgical lighting.',
                'methodology': (
                    'Eliminates double AC-DC conversion losses, extending battery autonomy by 28% and enabling non-specialist clinic nurses to swap battery packs.'
                ),
                'expected_timeline': '14 weeks (Hardware certification + 3-clinic pilot)',
                'estimated_budget': Decimal('64000.00'),
                'trl_level': 6,
                'status': SolutionProposal.Status.SHORTLISTED,
            },
        )

        SolutionVote.objects.get_or_create(solution=sol_water, user=users['maya_aquapure'])
        SolutionVote.objects.get_or_create(solution=sol_water, user=users['ananya_civic'])
        SolutionVote.objects.get_or_create(solution=sol_cold, user=users['rohan_aerogrid'])
        SolutionVote.objects.get_or_create(solution=sol_microgrid, user=users['rohan_aerogrid'])

        # 6. Partnerships & Milestones
        p1, created = Partnership.objects.get_or_create(
            title='SafeSchool Water Consortium (Rajasthan 10-School Pilot)',
            defaults={
                'challenge': challenges['Low-Cost Arsenic & Fluoride Filtration for Rural Government Schools'],
                'solution': sol_water,
                'lead_university': orgs['IIT Civic Systems Lab'],
                'industry_partner': orgs['AquaPure Industries'],
                'civic_partner': orgs['GramSwasthya Civic Trust'],
                'created_by': users['maya_aquapure'],
                'commitment_type': Partnership.CommitmentType.PILOT_DEPLOYMENT,
                'resource_commitment': '$48,000 pilot grant + FRP vessel fabrication + 3 field engineers',
                'summary': 'Joint deployment of 10 gravity-fed arsenic & fluoride filtration units with 6-month water quality auditing.',
                'status': Partnership.Status.MILESTONE_REVIEW,
                'start_date': date.today() - timedelta(days=45),
                'target_end_date': date.today() + timedelta(days=75),
            },
        )
        if created:
            Milestone.objects.bulk_create([
                Milestone(
                    partnership=p1,
                    title='Lab Breakthrough & Adsorption Media Certification',
                    description='Validate fluoride & arsenic reduction across 5,000L simulated borewell cycles.',
                    status=Milestone.Status.COMPLETED,
                    deliverable_notes='NABL lab report verified < 0.6 mg/L fluoride and < 5 ppb arsenic.',
                    due_date=date.today() - timedelta(days=20),
                    order=1,
                ),
                Milestone(
                    partnership=p1,
                    title='Industrial Housing Fabrication (10 Units)',
                    description='AquaPure manufacturing team produces food-grade FRP columns & cartridge housings.',
                    status=Milestone.Status.COMPLETED,
                    deliverable_notes='All 10 units shipped to Barmer district hub.',
                    due_date=date.today() - timedelta(days=5),
                    order=2,
                ),
                Milestone(
                    partnership=p1,
                    title='School Installation & Telemetry Calibration',
                    description='Install units across 10 rural schools and train local staff on backwash protocol.',
                    status=Milestone.Status.IN_PROGRESS,
                    due_date=date.today() + timedelta(days=20),
                    order=3,
                ),
                Milestone(
                    partnership=p1,
                    title='90-Day Community Water Quality Audit',
                    description='Independent weekly sampling and open impact report publication.',
                    status=Milestone.Status.PENDING,
                    due_date=date.today() + timedelta(days=70),
                    order=4,
                ),
            ])

        p2, created = Partnership.objects.get_or_create(
            title='AgriChill Solar Cold-Chain Co-Development',
            defaults={
                'challenge': challenges['Solar-Powered Cold-Chain Pods for Smallholder Vegetable Growers'],
                'solution': sol_cold,
                'lead_university': orgs['National Institute of Clean Energy'],
                'industry_partner': orgs['AeroGrid CleanTech'],
                'civic_partner': orgs['GramSwasthya Civic Trust'],
                'created_by': users['rohan_aerogrid'],
                'commitment_type': Partnership.CommitmentType.PROTOTYPING,
                'resource_commitment': '$55,000 co-funding + AeroGrid LoRa/GSM telemetry stack + assembly bay',
                'summary': 'Translating university PCM thermal battery IP into a rugged farm-gate cold-storage pod.',
                'status': Partnership.Status.ACTIVE,
                'start_date': date.today() - timedelta(days=15),
                'target_end_date': date.today() + timedelta(days=90),
            },
        )
        if created:
            Milestone.objects.bulk_create([
                Milestone(
                    partnership=p2,
                    title='Thermal Load Modeling & PCM Plate Sizing',
                    description='Finalize phase-change salt-hydrate mass for 2-ton tomato cooling load.',
                    status=Milestone.Status.COMPLETED,
                    due_date=date.today() - timedelta(days=2),
                    order=1,
                ),
                Milestone(
                    partnership=p2,
                    title='AeroGrid Telemetry & Inverter Firmware Integration',
                    description='Integrate remote compressor modulation and farmer SMS temperature alerts.',
                    status=Milestone.Status.IN_PROGRESS,
                    due_date=date.today() + timedelta(days=25),
                    order=2,
                ),
                Milestone(
                    partnership=p2,
                    title='Nashik Farmer Cooperative Field Trial',
                    description='Deploy 2 pods during peak summer harvest and measure spoilage reduction.',
                    status=Milestone.Status.PENDING,
                    due_date=date.today() + timedelta(days=80),
                    order=3,
                ),
            ])

        # 7. Discussion Comments
        DiscussionComment.objects.get_or_create(
            challenge=challenges['Low-Cost Arsenic & Fluoride Filtration for Rural Government Schools'],
            author=users['dr_mehta_lab'],
            body='We tested local groundwater TDS samples from Barmer (1,400–2,100 ppm). Our gravity bio-char composite holds steady flow without electric booster pumps.',
        )
        DiscussionComment.objects.get_or_create(
            challenge=challenges['Low-Cost Arsenic & Fluoride Filtration for Rural Government Schools'],
            author=users['maya_aquapure'],
            body='AquaPure can supply standardized 10-inch FRP cartridges and train district technicians on safe spent-media disposal.',
        )
        DiscussionComment.objects.get_or_create(
            challenge=challenges['Converting Rice-Husk Agricultural Residue into Biodegradable Food Containers'],
            author=users['rohan_aerogrid'],
            body='Interested in co-sponsoring a university mechanical engineering capstone for low-energy hydraulic pressing molds.',
        )

        # 8. Bookmarks & Funding Pledges
        ChallengeBookmark.objects.get_or_create(
            challenge=challenges['Low-Cost Arsenic & Fluoride Filtration for Rural Government Schools'],
            user=users['rohan_aerogrid'],
        )
        ChallengeBookmark.objects.get_or_create(
            challenge=challenges['Modular DC Solar Microgrids for Off-Grid Maternal Health Clinics'],
            user=users['dr_mehta_lab'],
        )
        FundingPledge.objects.get_or_create(
            challenge=challenges['Low-Cost Arsenic & Fluoride Filtration for Rural Government Schools'],
            sponsor=users['maya_aquapure'],
            defaults={
                'organization': orgs['AquaPure Industries'],
                'amount': Decimal('48000.00'),
                'note': '10 FRP filtration housings + engineering deployment',
            },
        )
        FundingPledge.objects.get_or_create(
            challenge=challenges['Solar-Powered Cold-Chain Pods for Smallholder Vegetable Growers'],
            sponsor=users['rohan_aerogrid'],
            defaults={
                'organization': orgs['AeroGrid CleanTech'],
                'amount': Decimal('55000.00'),
                'note': 'Solar hardware + LoRaWAN telemetry pilot grant',
            },
        )

        self.stdout.write(self.style.SUCCESS('Successfully seeded CivicBridge database!'))
