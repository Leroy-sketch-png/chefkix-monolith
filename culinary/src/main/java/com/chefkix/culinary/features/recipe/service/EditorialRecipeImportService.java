package com.chefkix.culinary.features.recipe.service;

import com.chefkix.culinary.common.enums.RecipeStatus;
import com.chefkix.culinary.common.enums.RecipeVisibility;
import com.chefkix.culinary.common.dto.query.RecipeSearchQuery;
import com.chefkix.culinary.features.recipe.dto.request.RecipeRequest;
import com.chefkix.culinary.features.recipe.entity.Recipe;
import com.chefkix.culinary.features.recipe.mapper.RecipeMapper;
import com.chefkix.culinary.features.recipe.repository.RecipeRepository;
import com.chefkix.shared.exception.AppException;
import com.chefkix.shared.exception.ErrorCode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.SerializationFeature;
import jakarta.validation.Valid;
import jakarta.validation.Validator;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.HexFormat;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;
import java.util.UUID;
import java.util.Set;
import java.io.IOException;
import lombok.RequiredArgsConstructor;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.stereotype.Service;
import org.springframework.data.domain.PageRequest;

/** Bounded first-party import. Publication uses the same domain gates as ordinary drafts. */
@Service
@RequiredArgsConstructor
public class EditorialRecipeImportService {
    // Reviewed serialized batch, including canonical English content and media provenance.
    // Normalize checkout line endings before checking the pinned digest.
    static final String REVIEWED_CATALOG_SHA256 = "f2ab5aba81ce7ff19fec978db0f487afaf6be5cfe58c72b509853566fed2a9c1";
    static final Set<String> VIETNAMESE_KEYS = Set.of(
            "ca-phe-sua-da", "goi-cuon-tom-thit", "banh-xeo",
            "com-tam-suon-nuong", "bun-cha-ha-noi", "che-dau-den");
    private static final Map<String, String> VIETNAMESE_TITLES = Map.of(
            "ca-phe-sua-da", "Cà phê sữa đá", "goi-cuon-tom-thit", "Gỏi cuốn tôm thịt",
            "banh-xeo", "Bánh xèo", "com-tam-suon-nuong", "Cơm tấm sườn nướng",
            "bun-cha-ha-noi", "Bún chả Hà Nội", "che-dau-den", "Chè đậu đen");
    static final Set<String> KITCHEN_KEYS = Set.of("thit-kho-trung", "che-chuoi-bot-bang");
    private static final Map<String, String> KITCHEN_TITLES = Map.of(
            "thit-kho-trung", "Thịt kho trứng", "che-chuoi-bot-bang", "Chè chuối bột báng");
    private static final String KITCHEN_SHA256 = "b414b2e2a3a8214772f9c49f758d7352198ba3a03d60cf63335d8281f4b4d14c";
    public record Item(@NotBlank String sourceKey, @Valid RecipeRequest recipe,
                       @NotBlank String mediaSource, @NotBlank String mediaLicense,
                       @NotBlank String mediaAttribution) {}
    public record Batch(String authorId, @Size(min = 1, max = 6) List<@Valid Item> items) {}
    public record Result(String sourceKey, String id, String state, String payloadHash) {}
    public record Readback(String sourceKey, String id, String title, String payloadHash, boolean contentMatches,
                           boolean published, boolean publicVisible, boolean searchVisible) {}
    private record Planned(Item item, Recipe recipe, boolean exists) {}

    private final RecipeRepository recipes;
    private final RecipeMapper mapper;
    private final DraftService drafts;
    private final Validator validator;
    private final ObjectMapper json;
    private final EditorialOperationLock lock;

    /** Load only the reviewed catalog. No caller-supplied author or content. */
    @PreAuthorize("@localEditorialAccess.isAuthorized(authentication)")
    public List<Result> vietnameseCatalog(boolean apply) {
        Batch batch = loadCatalog(false);
        return apply ? publish(batch) : preview(batch);
    }

    private Batch loadCatalog(boolean kitchen) {
        Batch batch = loadTemplate(kitchen);
        if (batch.authorId() != null) throw conflict();
        return batch;
    }

    private Batch loadTemplate(boolean kitchen) {
        try (var stream = getClass().getResourceAsStream(kitchen ? "/editorial/vietnamese-kitchen-2.json" : "/editorial/vietnamese-recipes.json")) {
            if (stream == null) throw new IllegalStateException("Editorial catalog missing");
            String catalog = new String(stream.readAllBytes(), StandardCharsets.UTF_8).replace("\r\n", "\n");
            String digest = HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256")
                    .digest(catalog.getBytes(StandardCharsets.UTF_8)));
            if (!(kitchen ? KITCHEN_SHA256 : REVIEWED_CATALOG_SHA256).equals(digest))
                throw new IllegalStateException("Editorial catalog differs from reviewed batch");
            Batch template = json.readValue(catalog, Batch.class);
            if (template.items() == null || template.items().size() != (kitchen ? KITCHEN_KEYS : VIETNAMESE_KEYS).size()
                    || !template.items().stream().map(Item::sourceKey).collect(java.util.stream.Collectors.toSet())
                    .equals(kitchen ? KITCHEN_KEYS : VIETNAMESE_KEYS)) throw conflict();
            return template;
        } catch (IOException | java.security.NoSuchAlgorithmException e) {
            throw new IllegalStateException("Editorial catalog unreadable", e);
        }
    }

    /** Local operator preflight validates the exact catalog without writing. */
    @PreAuthorize("@localEditorialAccess.isAuthorized(authentication)")
    public List<String> operatorPreview() {
        var planned = plan(loadCatalog(false));
        for (var p : planned) {
            try {
                drafts.checkEditorialRecipe(p.recipe());
            } catch (AppException e) {
                throw new EditorialPreflightException(EditorialPreflightException.Gate.VALIDATION,
                        p.item().sourceKey(), e.getErrorCode());
            }
        }
        return planned.stream().map(p -> p.item().sourceKey() + ":" + (p.exists() ? "existing" : "new")).toList();
    }

    @PreAuthorize("@localEditorialAccess.isAuthorized(authentication)")
    public List<String> kitchenPreview() {
        var planned = plan(loadCatalog(true), true);
        for (var p : planned) drafts.checkEditorialRecipe(p.recipe());
        return planned.stream().map(p -> p.item().sourceKey() + ":" + (p.exists() ? "existing" : "new")).toList();
    }

    @PreAuthorize("@localEditorialAccess.isAuthorized(authentication)")
    public List<Result> kitchenCatalog(boolean apply) {
        var batch = loadCatalog(true);
        if (!apply) return plan(batch, true).stream()
                .map(p -> result(p.recipe(), p.exists() ? "existing" : "new")).toList();
        try (var lease = lock.acquire()) { return publishLocked(batch, lease, true); }
    }

    /** Public-query readback. A missing search result is pending, never a reason to republish. */
    @PreAuthorize("@localEditorialAccess.isAuthorized(authentication)")
    public List<Readback> vietnameseReadback() {
        return readback(false);
    }

    @PreAuthorize("@localEditorialAccess.isAuthorized(authentication)")
    public List<Readback> kitchenReadback() { return readback(true); }

    private List<Readback> readback(boolean kitchen) {
        var batch = loadCatalog(kitchen);
        var results = new ArrayList<Readback>();
        for (var item : batch.items()) {
            String id = catalogId(item.sourceKey());
            var actual = recipes.findById(id).orElse(null);
            boolean matches = actual != null && sameContent(actual, expectedRecipe(item));
            boolean published = matches && actual.getStatus() == RecipeStatus.PUBLISHED;
            boolean visible = published && actual.getRecipeVisibility() == RecipeVisibility.PUBLIC;
            boolean searchable = visible && searchContains(id, item.recipe().getTitle())
                    && searchContains(id, item.sourceKey().replace('-', ' '));
            results.add(new Readback(item.sourceKey(), id, item.recipe().getTitle(),
                    actual == null ? null : actual.getEditorialPayloadHash(),
                    matches, published, visible, searchable));
        }
        return results;
    }

    private boolean searchContains(String id, String query) {
        return recipes.searchRecipes(RecipeSearchQuery.builder().query(query).build(), PageRequest.of(0, 100))
                .getContent().stream().anyMatch(r -> id.equals(r.getId()));
    }

    static boolean isReviewedSourceKey(String key) {
        return key != null && (VIETNAMESE_KEYS.contains(key) || KITCHEN_KEYS.contains(key));
    }

    static String catalogId(String sourceKey) {
        return UUID.nameUUIDFromBytes(("editorial:" + PlatformEditorialAuthor.KEY + ":" + sourceKey)
                .getBytes(StandardCharsets.UTF_8)).toString();
    }

    List<Result> preview(Batch batch) {
        var plan = plan(batch);
        plan.forEach(p -> drafts.checkEditorialRecipe(p.recipe()));
        return plan.stream().map(p -> result(p.recipe(), p.exists() ? "existing" : "new")).toList();
    }

    List<Result> publish(Batch batch) {
        try (var lease = lock.acquire()) {
            return publishLocked(batch, lease);
        }
    }

    private List<Result> publishLocked(Batch batch, EditorialOperationLock.Lease lease) {
        return publishLocked(batch, lease, false);
    }

    private List<Result> publishLocked(Batch batch, EditorialOperationLock.Lease lease, boolean kitchen) {
        // Check the whole batch before inserting anything. A failure after insertion
        // leaves the deterministic draft ID available for reconciliation and replay.
        var plan = plan(batch, kitchen);
        plan.forEach(p -> drafts.checkEditorialRecipe(p.recipe()));
        var results = new ArrayList<Result>();
        for (var p : plan) {
            lease.renew();
            Recipe recipe = p.exists() ? recipes.findById(p.recipe().getId()).orElseThrow(this::conflict)
                    : recipes.insert(p.recipe());
            if (!sameContent(recipe, p.recipe())) throw conflict();
            if (recipe.getStatus() == RecipeStatus.DRAFT) {
                lease.renew();
                drafts.publishEditorialRecipe(recipe.getId());
                recipe = recipes.findById(recipe.getId()).orElseThrow(this::conflict);
            }
            if (recipe.getStatus() != RecipeStatus.PUBLISHED || recipe.getRecipeVisibility() != RecipeVisibility.PUBLIC
                    || !sameContent(recipe, p.recipe())) throw conflict();
            results.add(result(recipe, "published"));
        }
        return results;
    }

    private List<Planned> plan(Batch batch) { return plan(batch, false); }

    private List<Planned> plan(Batch batch, boolean kitchen) {
        var allowedKeys = kitchen ? KITCHEN_KEYS : VIETNAMESE_KEYS;
        var localizedTitles = kitchen ? KITCHEN_TITLES : VIETNAMESE_TITLES;
        if (batch == null || batch.authorId() != null || batch.items() == null
                || !validator.validate(batch).isEmpty()) throw conflict();
        var keys = new HashSet<String>();
        var titles = new HashSet<String>();
        var planned = new ArrayList<Planned>();
        for (var item : batch.items()) {
            if (item == null || item.recipe() == null || !allowedKeys.contains(item.sourceKey())
                    || !keys.add(item.sourceKey())) throw conflict();
            var r = item.recipe();
            if (r.getTitle() == null || !titles.add(r.getTitle().strip().toLowerCase(Locale.ROOT))
                    || r.getDescription() == null || r.getDescription().isBlank()
                    || r.getServings() <= 0 || r.getFullIngredientList() == null || r.getFullIngredientList().isEmpty()
                    || r.getSteps() == null || r.getSteps().isEmpty() || r.getCoverImageUrl() == null
                    || r.getCoverImageUrl().size() != 1 || !validCover(r.getCoverImageUrl().get(0), item.sourceKey())
                    || !https(item.mediaSource()) || !allowedLicense(item.mediaLicense())) throw conflict();
            for (int i = 0; i < r.getSteps().size(); i++) {
                if (r.getSteps().get(i) == null || r.getSteps().get(i).getStepNumber() != i + 1) throw conflict();
            }
            var expected = expectedRecipe(item);
            var existing = recipes.findById(expected.getId());
            if (existing.isPresent() && !sameContent(existing.get(), expected)) throw conflict();
            // Existence queries detect collisions without loading other users' recipes.
            String expectedId = expected.getId();
            if (recipes.existsByTitleIgnoreCaseAndIdNot(r.getTitle(), expectedId)
                    || recipes.existsByTitleIgnoreCaseAndIdNot(item.sourceKey().replace('-', ' '), expectedId)
                    || recipes.existsByTitleIgnoreCaseAndIdNot(localizedTitles.get(item.sourceKey()), expectedId))
                throw new EditorialPreflightException(EditorialPreflightException.Gate.TITLE_COLLISION,
                        item.sourceKey(), ErrorCode.INVALID_REQUEST);
            if (recipes.existsByEditorialSourceKeyAndIdNot(item.sourceKey(), expectedId))
                throw new EditorialPreflightException(EditorialPreflightException.Gate.SOURCE_COLLISION,
                        item.sourceKey(), ErrorCode.INVALID_REQUEST);
            if (existing.isPresent() && existing.get().getStatus() != RecipeStatus.DRAFT
                    && existing.get().getStatus() != RecipeStatus.PUBLISHED) throw conflict();
            planned.add(new Planned(item, expected, existing.isPresent()));
        }
        return planned;
    }

    private Recipe expectedRecipe(Item item) {
        var r = item.recipe();
        // Do not import reward, validation or enrichment metadata.
        var clean = RecipeRequest.builder().title(r.getTitle()).description(r.getDescription())
                .coverImageUrl(r.getCoverImageUrl()).difficulty(r.getDifficulty())
                .prepTimeMinutes(r.getPrepTimeMinutes()).cookTimeMinutes(r.getCookTimeMinutes())
                .totalTimeMinutes(r.getTotalTimeMinutes()).servings(r.getServings())
                .cuisineType(r.getCuisineType()).mealRole(r.getMealRole())
                .fullIngredientList(r.getFullIngredientList()).steps(r.getSteps()).build();
        var provenance = Map.of("source", item.mediaSource(), "license", item.mediaLicense(),
                "attribution", item.mediaAttribution());
        var expected = mapper.toRecipe(clean);
        expected.setId(catalogId(item.sourceKey()));
        expected.setUserId(null);
        expected.setEditorialAuthorKey(PlatformEditorialAuthor.KEY);
        expected.setStatus(RecipeStatus.DRAFT);
        expected.setEditorialSourceKey(item.sourceKey());
        expected.setEditorialProvenance(provenance);
        expected.setEditorialPayloadHash(hash(List.of(clean, provenance)));
        return expected;
    }

    private boolean sameContent(Recipe actual, Recipe expected) {
        return Objects.equals(actual.getUserId(), expected.getUserId())
                && Objects.equals(actual.getEditorialAuthorKey(), expected.getEditorialAuthorKey())
                && Objects.equals(actual.getEditorialSourceKey(), expected.getEditorialSourceKey())
                && Objects.equals(actual.getEditorialPayloadHash(), expected.getEditorialPayloadHash())
                && Objects.equals(actual.getEditorialProvenance(), expected.getEditorialProvenance())
                && Objects.equals(actual.getTitle(), expected.getTitle())
                && Objects.equals(actual.getDescription(), expected.getDescription())
                && Objects.equals(actual.getCoverImageUrl(), expected.getCoverImageUrl())
                && actual.getDifficulty() == expected.getDifficulty() && actual.getMealRole() == expected.getMealRole()
                && Objects.equals(actual.getCuisineType(), expected.getCuisineType())
                && actual.getPrepTimeMinutes() == expected.getPrepTimeMinutes()
                && actual.getCookTimeMinutes() == expected.getCookTimeMinutes()
                && actual.getTotalTimeMinutes() == expected.getTotalTimeMinutes()
                && actual.getServings() == expected.getServings()
                && Objects.equals(actual.getFullIngredientList(), expected.getFullIngredientList())
                && Objects.equals(actual.getSteps(), expected.getSteps());
    }

    private String hash(Object value) {
        try {
            byte[] bytes = json.writer().with(SerializationFeature.ORDER_MAP_ENTRIES_BY_KEYS).writeValueAsBytes(value);
            return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes));
        } catch (Exception e) { throw new IllegalStateException("Cannot hash editorial payload", e); }
    }
    private boolean https(String value) {
        try {
            var uri = URI.create(value);
            return "https".equals(uri.getScheme()) && uri.getHost() != null && uri.getUserInfo() == null;
        } catch (RuntimeException e) { return false; }
    }
    private boolean validCover(String value, String sourceKey) {
        // Bundled covers use the frontend's same-origin path so its credit link
        // and image resolve together. Never accept arbitrary relative paths.
        return ("/chefkix-bep/" + sourceKey + ".webp").equals(value) || https(value);
    }
    private boolean allowedLicense(String license) {
        return List.of("CC BY 2.0", "CC BY-SA 2.0", "CC BY-SA 4.0", "Public domain", "Pexels License").contains(license);
    }
    private Result result(Recipe r, String state) {
        return new Result(r.getEditorialSourceKey(), r.getId(), state, r.getEditorialPayloadHash());
    }
    private AppException conflict() { return new AppException(ErrorCode.INVALID_REQUEST); }
}
