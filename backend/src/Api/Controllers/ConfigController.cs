using Application.Chat;
using Application.Common;
using Application.Rag;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;

namespace Api.Controllers;

[ApiController]
[Authorize]
public class ConfigController(ConversationScopeSettings scope) : ControllerBase
{
    /// <summary><c>multiRepository</c> is true when RAG_QUERY_API=multi; <c>scopeMax</c> is CONVERSATION_SCOPE_MAX.</summary>
    [HttpGet("api/config")]
    public AppConfigDto Get() => new(scope.MultiQuery, scope.Max, RagLanguages.All);
}
