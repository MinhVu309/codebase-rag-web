namespace Application.Common;

/// <summary>What the frontend needs to know to shape its UI. Never add secrets, RAG addresses or index ids here.</summary>
public record AppConfigDto(bool MultiRepository, int ScopeMax, IReadOnlyList<string> SupportedLanguages);
