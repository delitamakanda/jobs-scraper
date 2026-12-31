from django.db.models import OuterRef, Q, Subquery
from rest_framework import viewsets, permissions, status
from rest_framework.response import Response
from rest_framework.decorators import action
from apps.jobs.models import JobMatch, JobOffer
from apps.applications.models import Application
from apps.jobs.serializers import JobOfferSerializer, ImportJobUrlSerializer, JobOfferFilterSerializer
from apps.ai.serializers import GenerateCoverLetterSerializer, GenerateInterviewPrepSerializer
from apps.jobs.services.job_importer import import_job_from_url
from apps.ai.services.job_analyzer import analyze_job_offer
from apps.ai.services.matcher import match_job_with_profile
from apps.ai.services.content_generator import generate_cover_letter_for_job, generate_interview_prep_for_job
from apps.core.paginators import CountlessPaginator

class JobOfferViewSet(viewsets.ModelViewSet):
    serializer_class = JobOfferSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return JobOffer.objects.filter(user=self.request.user)
    
    def list(self, request, *args, **kwargs):
        filters = JobOfferFilterSerializer(data=request.query_params)
        filters.is_valid(raise_exception=True)
        params = filters.validated_data

        jobs = self.get_queryset()
        if params.get('q'):
            jobs = jobs.filter(Q(title__icontains=params['q']) | Q(company__icontains=params['q']))
        if params.get('status'):
            jobs = jobs.filter(
                id__in=Application.objects.filter(status=params['status']).values('job_offer_id')
            )
        if 'min_score' in params:
            latest_score = JobMatch.objects.filter(job_offer=OuterRef('pk')).order_by('-created_at', '-id').values('score')[:1]
            jobs = jobs.annotate(latest_score=Subquery(latest_score)).filter(latest_score__gte=params['min_score'])

        paginator = CountlessPaginator(jobs, per_page=10)
        queryset = paginator.get_page(params['page'])
        serializer = JobOfferSerializer(queryset, many=True)
        return Response({
            'has_next': queryset.has_next(),
            'has_previous': queryset.has_previous(),
            'results': serializer.data
        })
    
    def perform_create(self, serializer):
        Application.objects.create(
            job_offer=serializer.instance
        )
        serializer.save(user=self.request.user)
    
    @action(detail=False, methods=['post'], url_path='import-url')
    def import_url(self, request):
        serializer = ImportJobUrlSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            job = import_job_from_url(
                url=serializer.validated_data['url'],
                user=request.user
            )
        except Exception as e:
            return Response({'detail': str(e), 'message': 'Import impossible'}, status=status.HTTP_422_UNPROCESSABLE_ENTITY)
        
        return Response(JobOfferSerializer(job).data, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=['post'])
    def analyze(self, request, pk=None):
        job = self.get_object()
        result = analyze_job_offer(job)
        return Response({
            'message': 'Job analysis completed',
            'analysis': result,
            'job': JobOfferSerializer(job).data
        })
    
    @action(detail=True, methods=['post'])
    def match(self, request, pk=None):
        job = self.get_object()
        result = match_job_with_profile(job, request.user)

        return Response({
            'message': 'Job matching completed',
            'match': result,
        })

    @action(detail=True, methods=['post'], url_path='generate-cover-letter')
    def generate_cover_letter(self, request, pk=None):
        job = self.get_object()
        profile = request.user.candidate
        serializer = GenerateCoverLetterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cover_letter = generate_cover_letter_for_job(job=job, profile=profile, **serializer.validated_data)
        return Response({
            'message': 'Cover letter generated',
            'data': {
                'content': cover_letter,
            }
        })
    
    @action(detail=True, methods=['post'], url_path='generate-interview-prep')
    def generate_interview_prep(self, request, pk=None):
        job = self.get_object()
        profile = request.user.candidate
        serializer = GenerateInterviewPrepSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        prep = generate_interview_prep_for_job(job=job, profile=profile, **serializer.validated_data)
        return Response({
            'message': 'Interview prep generated',
            'data': {
                'content': prep,
            }
        })