"""
Crawl Worker - Background job for crawling discovered URLs
"""
from celery import current_task
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict, Any
import uuid
from datetime import datetime
import re
from urllib.parse import urlparse, parse_qs

from app.workers.celery_app import celery_app
from app.core.database import AsyncSessionLocal, run_async
from app.database.models import DiscoveredURL, SourceDocument, DiscoveryResult
from app.database.repositories.crawl_repository import CrawlRepository
from app.database.repositories.search_repository import SearchRepository
from app.crawler.crawler import Crawler
from app.extraction.business_extractor import BusinessExtractor
from app.extraction.contact_extractor import ContactExtractor


class CrawlFailure(RuntimeError):
    """A crawl error safe to include in task results and user-facing diagnostics."""


def _lead_extraction_metadata(
    search_intent: str,
    entity_type: str = "organization",
) -> Dict[str, str]:
    if search_intent == "qualification":
        return {
            "status": "skipped",
            "reason": (
                "Qualification searches retain only person-centered public evidence. "
                "Course catalogs and provider marketing pages are not treated as people."
            ),
        }
    if search_intent != "seller" or entity_type not in {"company", "organization"}:
        return {
            "status": "candidate",
            "reason": (
                "This page is retained as a discovery candidate with its source "
                "evidence; it is not asserted to be a verified company lead."
            ),
        }
    return {"status": "pending"}


def _evidence_excerpt(text: str, query: str, max_length: int = 500) -> str:
    sentences = re.split(r"(?<=[.!?])\s+|\n+", text or "")
    query_terms = {
        term.lower()
        for term in re.findall(r"\w{3,}", query)
    }
    ignored = {"find", "people", "person", "company", "companies", "organization"}
    query_terms -= ignored
    best_sentence = ""
    best_score = 0
    for sentence in sentences:
        candidate = re.sub(r"\s+", " ", sentence).strip()
        if len(candidate) < 40:
            continue
        score = sum(term in candidate.lower() for term in query_terms)
        if score > best_score:
            best_sentence = candidate
            best_score = score
    excerpt = best_sentence or re.sub(r"\s+", " ", text or "").strip()
    return excerpt[:max_length]


def _is_aggregated_listing_page(url: str, title: str, text: str) -> bool:
    path = urlparse(url)
    title_text = (title or "").lower()
    has_pagination = any(
        key.lower() in {"page", "offset", "start"}
        for key in parse_qs(path.query)
    )
    looks_like_index = bool(re.search(
        r"\b(?:result page|search results?|directory|cars? for sale|"
        r"vehicles? for sale|classifieds?|category)\b",
        title_text,
    )) or any(part in path.path.lower() for part in ("/directory/", "/category/", "/search/"))
    repeated_listings = len(re.findall(r"\b(?:price|for sale|private seller)\b", text or "", re.I)) >= 4
    return has_pagination or (looks_like_index and repeated_listings)


def _public_page_contacts(text: str) -> list[Dict[str, str]]:
    emails = ContactExtractor.extract_emails(text)
    extracted_phones = set(ContactExtractor.extract_phones(text))
    phones = set()
    contact_context = re.compile(r"\b(?:phone|tel|telephone|call|whatsapp|contact)\b", re.I)
    for pattern in ContactExtractor.PHONE_PATTERNS:
        for match in re.finditer(pattern, text or ""):
            digits = re.sub(r"\D", "", match.group(0))
            if digits not in extracted_phones:
                continue
            context = text[max(0, match.start() - 50):match.end() + 50]
            if contact_context.search(context):
                phones.add(digits)
    return (
        [{"type": "email", "value": email} for email in emails[:10]]
        + [{"type": "phone", "value": phone} for phone in sorted(phones)[:10]]
    )


def _qualification_person_evidence(text: str, title: str = "", url: str = "") -> Dict[str, Any]:
    combined = f"{title}\n{text or ''}"
    parsed_url = urlparse(url)
    provider_domains = (
        "coursera.org", "edx.org", "udemy.com", "deeplearning.ai",
        "mygreatlearning.com", "greatlearning.com", "aicerts.ai",
        "skillshare.com", "codecademy.com", "linkedin.com/learning",
    )
    if any(domain in parsed_url.netloc.lower() for domain in provider_domains):
        profile_paths = ("/in/", "/profile/", "/users/", "/people/", "/credentials/", "/badges/")
        if not any(part in parsed_url.path.lower() for part in profile_paths):
            return {
                "type": "not_person_evidence",
                "quote": None,
                "note": "This is a course, training, or provider page rather than a verified individual achievement.",
            }

    first_person_patterns = (
        r"\b(?:i|i've|i\’ve)\s+(?:have\s+)?(?:just\s+)?(?:completed|earned|graduated)\b.{0,160}",
        r"\b(?:i|i've|i\’ve)\s+(?:recently\s+)?(?:completed|earned|graduated)\s+(?:the\s+|a\s+|my\s+)?(?:[^.!?]{3,80})\b(?:course|certificate|certification|credential|program|degree)\b",
        r"\b(?:proud|happy|glad)\s+to\s+(?:announce|share)\b.{0,180}\b(?:completed|earned|graduated|certificate|certification|credential)\b",
        r"\b(?:just|recently)\s+(?:completed|earned|graduated)\s+(?:the\s+|a\s+|my\s+)?[^.!?]{3,80}\b(?:course|certificate|certification|credential|program|degree)\b",
    )
    profile_url = bool(re.search(
        r"/(?:in|users?|profile|people|credentials?|badges?|verify)/",
        url.lower(),
    ))
    profile_title = bool(re.search(
        r"\b(?:linkedin|credly|credential|profile|portfolio)\b",
        f"{title} {url}".lower(),
    ))

    for pattern in first_person_patterns:
        for sentence in re.split(r"(?<=[.!?])\s+|\n+", combined):
            if re.search(pattern, sentence, re.I):
                return {
                    "type": "explicit",
                    "quote": re.sub(r"\s+", " ", sentence).strip()[:500],
                    "note": "The page contains first-person or personal achievement wording.",
                }

    if profile_url or profile_title:
        profile_pattern = r"\b(?:completed|earned|graduated|certified|certificate|certification|credential|achievement)\b"
        for sentence in re.split(r"(?<=[.!?])\s+|\n+", combined):
            if re.search(profile_pattern, sentence, re.I):
                return {
                    "type": "explicit",
                    "quote": re.sub(r"\s+", " ", sentence).strip()[:500],
                    "note": "The page appears to be a public profile or credential record, but the person and achievement should still be verified.",
                }

    return {
        "type": "not_person_evidence",
        "quote": None,
        "note": "No person-centered completion, profile, or credential evidence was detected.",
    }


def _intent_evidence(text: str, intent: str, title: str = "", url: str = "") -> Dict[str, Any]:
    if intent == "qualification":
        return _qualification_person_evidence(text, title, url)

    patterns = {
        "buyer": r"\b(?:looking to buy|want(?:s)? to buy|seeking to purchase|for sale wanted)\b",
        "seller": r"\b(?:for sale|selling|available to buy|dealer)\b",
        "need": r"\b(?:looking for|seeking|request for proposal|tender|procurement)\b",
    }
    pattern = patterns.get(intent)
    matching_sentence = None
    if pattern:
        for sentence in re.split(r"(?<=[.!?])\s+|\n+", text or ""):
            if re.search(pattern, sentence, re.IGNORECASE):
                matching_sentence = re.sub(r"\s+", " ", sentence).strip()[:500]
                break
    return {
        "type": "explicit" if matching_sentence else ("inferred" if intent != "general" else "not_assessed"),
        "quote": matching_sentence,
        "note": (
            "This source text is a signal, not independent confirmation of current intent."
            if matching_sentence
            else "No explicit intent phrase was detected on this page."
        ),
    }


def _safe_crawl_error(error: object) -> str:
    if isinstance(error, CrawlFailure):
        return str(error)
    message = str(error)
    if "Blocked by robots.txt" in message:
        return "This website blocks automated crawling (robots.txt)."
    status_match = re.search(r"\b([45]\d\d)\b", message)
    if status_match:
        status = status_match.group(1)
        if status == "429":
            return "This website is rate-limiting requests. Try again later."
        return f"This website returned HTTP {status} and did not allow the page to be fetched."
    if "private" in message.lower() or "invalid url" in message.lower():
        return "This URL was blocked by GRIOT's safety checks."
    return "GRIOT could not fetch or parse this page. Try its homepage or another result."


@celery_app.task(bind=True, name="app.workers.crawl_worker.crawl_url")
def crawl_url(self, discovered_url_id: str) -> Dict[str, Any]:
    """
    Crawl a single discovered URL in the background
    
    Args:
        discovered_url_id: ID of the discovered URL to crawl
        
    Returns:
        Dictionary with crawl results
    """
    return run_async(_crawl_url_async(discovered_url_id, self))


async def _crawl_url_async(discovered_url_id: str, task) -> Dict[str, Any]:
    """Async implementation of URL crawling"""
    async with AsyncSessionLocal() as db:
        # Get discovered URL
        discovered_url = await CrawlRepository.get_discovered_url_by_id(
            db, uuid.UUID(discovered_url_id)
        )
        
        if not discovered_url:
            raise LookupError("Discovered URL not found")
        
        # Update status to crawling
        discovered_url.crawl_status = "crawling"
        discovered_url.crawl_error = None
        await db.commit()
        
        try:
            # Crawl the URL
            crawler = Crawler()
            crawled_data = await crawler.crawl_url(
                discovered_url.url,
                use_js_renderer=False,  # Can be made configurable
                respect_robots=True
            )
            
            if "error" in crawled_data:
                raise CrawlFailure(_safe_crawl_error(crawled_data["error"]))

            document_metadata = dict(crawled_data.get("metadata") or {})
            document_metadata["title"] = crawled_data.get("title")
            document_metadata["structured_data"] = (
                crawled_data.get("business_info", {}).get("structured_data", [])
            )
            search = await SearchRepository.get_by_id(db, discovered_url.search_id)
            search_intent = (search.structured_query or {}).get("search_intent", "seller")
            document_metadata["lead_extraction"] = _lead_extraction_metadata(search_intent)

            # Create source document
            source_document = SourceDocument(
                discovered_url_id=discovered_url.id,
                content_type=crawled_data["content_type"],
                raw_content=crawled_data.get("raw_content"),
                extracted_text=crawled_data.get("extracted_text"),
                doc_metadata=document_metadata,
                status="processed",
                content_hash=crawled_data.get("content_hash"),
                file_size_bytes=crawled_data.get("file_size_bytes"),
                retrieved_at=datetime.utcnow(),
                processed_at=datetime.utcnow(),
            )
            db.add(source_document)
            await db.flush()

            original_query = (search.structured_query or {}).get(
                "original_query", search.original_query
            )
            excerpt = _evidence_excerpt(
                crawled_data.get("extracted_text") or discovered_url.snippet or "",
                original_query,
            )
            contacts = crawled_data.get("extracted_text") or ""
            aggregated_listing_page = _is_aggregated_listing_page(
                discovered_url.url,
                crawled_data.get("title") or discovered_url.title or "",
                contacts,
            )
            public_contacts = (
                [] if aggregated_listing_page else _public_page_contacts(contacts)
            )
            candidate_type = (
                "listing index page"
                if aggregated_listing_page
                else (search.structured_query or {}).get("target_type", "matching results")
            )
            page_title = crawled_data.get("title") or discovered_url.title or discovered_url.domain or discovered_url.url
            intent_evidence = _intent_evidence(
                crawled_data.get("extracted_text") or "",
                search_intent,
                page_title,
                discovered_url.url,
            )

            is_qualification = search_intent == "qualification"
            has_person_evidence = (
                not is_qualification
                or intent_evidence.get("type") == "explicit"
            )

            if has_person_evidence:
                db.add(DiscoveryResult(
                    search_id=discovered_url.search_id,
                    source_document_id=source_document.id,
                    target_type=candidate_type,
                    label=page_title[:500],
                    summary=excerpt,
                    source_url=discovered_url.url,
                    match_score=discovered_url.relevance_score,
                    evidence={
                        "query": original_query,
                        "search_snippet": discovered_url.snippet,
                        "page_excerpt": excerpt,
                        "intent": search_intent,
                        "intent_evidence": intent_evidence,
                        "aggregated_listing_page": aggregated_listing_page,
                        "contact_note": (
                            "Contacts were not extracted because this page aggregates "
                            "multiple listings and cannot reliably attribute a number to one seller."
                            if aggregated_listing_page
                            else None
                        ),
                        "retrieved_at": datetime.utcnow().isoformat(),
                    },
                    public_contacts=public_contacts,
                ))
            else:
                source_document.doc_metadata = {
                    **(source_document.doc_metadata or {}),
                    "lead_extraction": {
                        "status": "skipped",
                        "reason": "No person-centered completion evidence was found; course and provider pages are excluded.",
                    },
                }
            await db.flush()
            
            # Update discovered URL status
            discovered_url.crawl_status = "completed"
            discovered_url.crawled_at = datetime.utcnow()
            await db.commit()
            
            # Trigger lead creation
            from app.workers.lead_worker import create_lead_from_document
            if (
                search_intent == "seller"
                and (search.structured_query or {}).get("entity_type")
                in {"company", "organization"}
            ):
                search_id = str(discovered_url.search_id) if discovered_url.search_id else None
                create_lead_from_document.delay(str(source_document.id), search_id)
            
            return {
                "discovered_url_id": str(discovered_url.id),
                "source_document_id": str(source_document.id),
                "status": "completed",
                "content_type": crawled_data["content_type"],
            }
        
        except Exception as e:
            await db.rollback()
            discovered_url = await CrawlRepository.get_discovered_url_by_id(
                db, uuid.UUID(discovered_url_id)
            )
            if discovered_url:
                discovered_url.crawl_status = "failed"
                discovered_url.crawl_error = _safe_crawl_error(e)
                await db.commit()
            raise CrawlFailure(_safe_crawl_error(e)) from None


@celery_app.task(bind=True, name="app.workers.crawl_worker.crawl_search_urls")
def crawl_search_urls(self, search_id: str) -> Dict[str, Any]:
    """
    Crawl all URLs for a search in the background
    
    Args:
        search_id: ID of the search
        
    Returns:
        Dictionary with crawl results
    """
    return run_async(_crawl_search_urls_async(search_id, self))


async def _crawl_search_urls_async(search_id: str, task) -> Dict[str, Any]:
    """Async implementation of crawling all search URLs"""
    async with AsyncSessionLocal() as db:
        # Get all pending URLs for the search
        discovered_urls = await CrawlRepository.get_pending_urls_for_search(
            db, uuid.UUID(search_id)
        )
        
        total_urls = len(discovered_urls)
        completed = 0
        failed = 0
        
        for discovered_url in discovered_urls:
            # Update task progress
            if task:
                task.update_state(
                    state="PROGRESS",
                    meta={
                        "total": total_urls,
                        "completed": completed,
                        "failed": failed,
                    }
                )
            
            # Queue individual crawl job
            result = crawl_url.delay(str(discovered_url.id))
            
            # For simplicity, we're just queuing them
            # In production, you might want to wait for results
            completed += 1
        
        return {
            "search_id": search_id,
            "total_urls": total_urls,
            "queued": completed,
        }


@celery_app.task(bind=True, name="app.workers.crawl_worker.extract_lead_from_document")
def extract_lead_from_document(self, source_document_id: str) -> Dict[str, Any]:
    """
    Extract lead information from a source document
    
    Args:
        source_document_id: ID of the source document
        
    Returns:
        Dictionary with extracted lead information
    """
    return run_async(_extract_lead_from_document_async(source_document_id, self))


async def _extract_lead_from_document_async(source_document_id: str, task) -> Dict[str, Any]:
    """Async implementation of lead extraction"""
    async with AsyncSessionLocal() as db:
        # Get source document
        source_document = await CrawlRepository.get_source_document_by_id(
            db, uuid.UUID(source_document_id)
        )
        
        if not source_document:
            return {"error": "Source document not found"}
        
        try:
            # Reconstruct crawled data for extraction
            crawled_data = {
                "url": source_document.discovered_url.url if source_document.discovered_url else "",
                "title": source_document.doc_metadata.get("title") if source_document.doc_metadata else None,
                "extracted_text": source_document.extracted_text,
                "content_type": source_document.content_type,
                "metadata": source_document.doc_metadata or {},
            }
            
            # Extract business information
            business_info = BusinessExtractor.extract_from_crawled_data(crawled_data)
            
            # Extract contact information
            contacts = ContactExtractor.extract_from_crawled_data(crawled_data)
            
            return {
                "source_document_id": str(source_document.id),
                "business_info": business_info,
                "contacts": contacts,
                "status": "completed",
            }
        
        except Exception as e:
            return {"error": str(e)}
