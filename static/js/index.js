const MAX_AUTHORS = 3;

function createResultItem(article)
{
    let authors = article["authors"].slice(0, MAX_AUTHORS).join(", ");
    if(article["authors"].length > MAX_AUTHORS)
        authors += " et al.";
    let details = [authors, article["year"]].filter(Boolean).join(" · ");
    // text() and attr() escape the values, which come from third parties.
    return $("<li class=\"collection-item\">").append(
        $("<a target=\"_blank\" rel=\"noopener noreferrer\">").attr("href", article["link"]).text(article["name"].join(" ")),
        $("<div class=\"grey-text text-darken-1\">").text(details)
    );
}

$(document).ready(function () {
    $(".modal").modal();
    let resultCollection = $(".result_collection_container");
    let searchForm = $("#search_form");
    let backToSearch = $("#back_to_search");
    backToSearch.hide();
    backToSearch.click(()=>{
        searchForm.show();
        resultCollection.hide();
    });
    resultCollection.hide();
    searchForm.show();
    $("#submit_search").click(()=> {
        searchForm.trigger("submit");
    });
    // Also covers the Enter key, which would otherwise navigate to the raw JSON response.
    searchForm.on("submit", event=>{
        event.preventDefault();
        $.ajax({
            url: "/",
            method: "POST",
            data: {"key": $("#key").val(), "hidden": $("#search_hidden").val()},
            success: data=>{
                data = JSON.parse(data);
                $(".result_collection .collection-item").remove();
                let items = data.flat().map(createResultItem);
                if(items.length === 0)
                    items.push($("<li class=\"collection-item\">").text("Nenhum resultado encontrado"));
                $(".result_collection").append(items);
                resultCollection.show();
                searchForm.hide();
                backToSearch.show();
            },
            error: err=>{
                console.error(err);
                M.toast({html: "Não foi possível realizar a busca"});
            }
        });
    });

    $("#authenticate_btn").click(()=>{
        let data = {
            "username": $("#username").val(),
            "password": $("#password").val(),
            "remember": $("#remember_switch").val(),
            "hidden": $("#login_hidden").val()
        };
        $.ajax({
            data: data,
            method: "POST",
            url: "/authenticate",
            success: data=>{
                data = JSON.parse(data);
                if(data[0]["result"])
                    window.location.reload();
                else
                    M.toast({html: "Usuário ou senha inválidos"});
            },
            error: err=>{
                console.log(err);
            }
        });
    });
});
