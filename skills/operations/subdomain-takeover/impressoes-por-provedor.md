# Subdomain takeover: o que cada provedor documenta

Abra nos passos 4 e 5 do fluxo. Consulta de 2026-11-30 à documentação oficial; só entra aqui o que a página afirma, e o que ela não traz está `não verificado`. Impressão digital de provedor envelhece rápido: antes de usar uma, abra a fonte de novo e anote a data. Reivindicar é o passo 7 do `SKILL.md` e só com o gate dele; o inverso de cada ação está na coluna "Remoção".

| Provedor | Posse do domínio (documentação) | Reivindicação | Remoção |
|---|---|---|---|
| Azure App Service e outros recursos Azure | Registro TXT `asuid.<subdomínio>` com o ID de verificação impede outra assinatura de validar o domínio; não impede criar recurso com o mesmo nome do CNAME | Provisionar recurso com o mesmo FQDN do CNAME pendente | Apagar o recurso na assinatura do operador; o nome volta a ficar livre |
| Azure, serviço de nuvem clássico (`cloudapp.net`) | Após apagar, o nome fica reservado: só assinaturas do mesmo locatário reutilizam, até a reserva expirar | Criar serviço com o mesmo nome, só depois da reserva | Apagar o serviço |
| Heroku | Qualquer usuário tenta adicionar qualquer domínio; um domínio entra em um só app; ao destruir o app o domínio é liberado | `heroku domains:add <domínio> -a <app>` | `heroku domains:remove <domínio> -a <app>`; destruir o app libera os domínios |
| GitHub Pages | Verificar o domínio por TXT protege também os subdomínios imediatos; excluir o repositório pode deixar o domínio tomável; verificar domínio usado por outra conta o libera dela | Definir o domínio personalizado nas configurações do Pages do repositório do operador | Remover o domínio personalizado nas configurações; a verificação por TXT se desfaz apagando o registro |

O que a mesma documentação diz de aviso: o Azure cita que o recurso apagado com CNAME mantido é "dangling DNS" e que CNAME é o mais exposto; o Heroku diz que registro curinga sem `heroku domains:add *.<domínio>` permite a outro app receber o tráfego; o GitHub documenta que, ao definir o domínio, uma verificação de DNS começa e, passando, o certificado é solicitado a uma autoridade pública.

## O que está `não verificado`

- A mensagem que cada provedor mostra para recurso inexistente: as páginas acima não a trazem, então nenhuma impressão de texto é dada aqui. Para qualquer provedor, abra a documentação oficial atual, copie a mensagem com a data e só então use-a no passo 4; sem fonte oficial, a impressão não sustenta `em validação`.
- Padrões de nome de cada provedor além dos que a página do Azure lista (`azurewebsites.net`, `azureedge.net`, `trafficmanager.net`, `cloudapp.azure.com`, `blob.core.windows.net`, `azure-api.net`, `azurefd.net`, `azurecontainer.io`).
- Armazenamento de objetos, CDNs e provedores de DNS (criação de zona para NS pendente): não consultados; trate como `não verificado` e registre o provedor como lacuna no `log.md`.
- Efeito de verificar o domínio por TXT em subdomínios mais profundos, e prazos de reserva: use só o que a página diz, sem estender.
